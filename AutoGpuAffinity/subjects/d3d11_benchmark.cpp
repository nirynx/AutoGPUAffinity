// Modern Direct3D 11 (DXGI Flip Model) GPU/driver affinity benchmark subject.
// Uses DXGI_SWAP_EFFECT_FLIP_DISCARD and ALLOW_TEARING when supported.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d11.h>
#include <dxgi1_5.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static volatile bool g_running = true;

LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_CLOSE || msg == WM_DESTROY || (msg == WM_KEYDOWN && wp == VK_ESCAPE)) {
        g_running = false;
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

static int parse_int_arg(const char* arg, const char* prefix, int* out) {
    size_t len = strlen(prefix);
    if (strncmp(arg, prefix, len) == 0) {
        *out = atoi(arg + len);
        return 1;
    }
    return 0;
}

int main(int argc, char** argv) {
    int fullscreen = 0;
    int width = 640;
    int height = 480;
    int fps_cap = 0;
    int triple_buffering = 0;
    int duration_sec = 0;

    for (int i = 1; i < argc; ++i) {
        parse_int_arg(argv[i], "--fullscreen=", &fullscreen);
        parse_int_arg(argv[i], "--width=", &width);
        parse_int_arg(argv[i], "--height=", &height);
        parse_int_arg(argv[i], "--fps_cap=", &fps_cap);
        parse_int_arg(argv[i], "--triple_buffering=", &triple_buffering);
        parse_int_arg(argv[i], "--duration=", &duration_sec);
    }
    if (width <= 0) width = 640;
    if (height <= 0) height = 480;

    WNDCLASSW wc = {0};
    wc.lpfnWndProc = WndProc;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = L"AGAD3D11Wnd";
    RegisterClassW(&wc);

    if (fullscreen) {
        width = GetSystemMetrics(SM_CXSCREEN);
        height = GetSystemMetrics(SM_CYSCREEN);
    }
    DWORD style = fullscreen ? WS_POPUP : WS_OVERLAPPEDWINDOW;
    HWND hwnd = CreateWindowExW(0, wc.lpszClassName, L"AutoGpuAffinity D3D11 Benchmark",
        style | WS_VISIBLE, 0, 0, width, height, NULL, NULL, wc.hInstance, NULL);
    if (!hwnd) {
        fprintf(stderr, "CreateWindowExW failed\n");
        return 1;
    }

    UINT allow_tearing = 0;
    IDXGIFactory5* factory5 = NULL;
    if (SUCCEEDED(CreateDXGIFactory1(__uuidof(IDXGIFactory5), (void**)&factory5))) {
        BOOL tearing_supported = FALSE;
        if (SUCCEEDED(factory5->CheckFeatureSupport(DXGI_FEATURE_PRESENT_ALLOW_TEARING, &tearing_supported, sizeof(tearing_supported))) && tearing_supported) {
            allow_tearing = DXGI_SWAP_CHAIN_FLAG_ALLOW_TEARING;
        }
        factory5->Release();
    }

    DXGI_SWAP_CHAIN_DESC sd = {0};
    sd.BufferCount = triple_buffering ? 3 : 2;
    sd.BufferDesc.Width = (UINT)width;
    sd.BufferDesc.Height = (UINT)height;
    sd.BufferDesc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    sd.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
    sd.OutputWindow = hwnd;
    sd.SampleDesc.Count = 1;
    sd.Windowed = TRUE;
    sd.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD;
    sd.Flags = allow_tearing;

    ID3D11Device* dev = NULL;
    ID3D11DeviceContext* ctx = NULL;
    IDXGISwapChain* sc = NULL;
    HRESULT hr = D3D11CreateDeviceAndSwapChain(
        NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0, NULL, 0, D3D11_SDK_VERSION,
        &sd, &sc, &dev, NULL, &ctx);
    if (FAILED(hr) || !sc) {
        fprintf(stderr, "D3D11CreateDeviceAndSwapChain failed: 0x%08lx\n", hr);
        DestroyWindow(hwnd);
        return 2;
    }

    ID3D11Texture2D* backbuffer = NULL;
    ID3D11RenderTargetView* rtv = NULL;
    if (SUCCEEDED(sc->GetBuffer(0, __uuidof(ID3D11Texture2D), (void**)&backbuffer))) {
        dev->CreateRenderTargetView(backbuffer, NULL, &rtv);
        backbuffer->Release();
    }

    LARGE_INTEGER freq, t_start, t_last, t_now;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t_start);
    t_last = t_start;
    double target_frame_sec = fps_cap > 0 ? (1.0 / fps_cap) : 0.0;
    float phase = 0.0f;

    MSG msg = {0};
    while (g_running) {
        while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
            if (msg.message == WM_QUIT) g_running = false;
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        if (!g_running) break;

        if (duration_sec > 0) {
            QueryPerformanceCounter(&t_now);
            if ((double)(t_now.QuadPart - t_start.QuadPart) / freq.QuadPart >= duration_sec) break;
        }

        phase += 0.005f;
        if (rtv) {
            float color[4] = {
                0.15f + 0.10f * sinf(phase),
                0.20f + 0.10f * cosf(phase),
                0.35f,
                1.0f
            };
            ctx->OMSetRenderTargets(1, &rtv, NULL);
            ctx->ClearRenderTargetView(rtv, color);
        }

        UINT present_flags = allow_tearing ? DXGI_PRESENT_ALLOW_TEARING : 0;
        hr = sc->Present(0, present_flags);
        if (hr == DXGI_ERROR_INVALID_CALL && allow_tearing) {
            sc->Present(0, 0);
        }

        if (target_frame_sec > 0.0) {
            do {
                QueryPerformanceCounter(&t_now);
            } while ((double)(t_now.QuadPart - t_last.QuadPart) / freq.QuadPart < target_frame_sec);
            t_last = t_now;
        }
    }

    if (rtv) rtv->Release();
    sc->Release();
    ctx->Release();
    dev->Release();
    DestroyWindow(hwnd);
    return 0;
}
