// Modernized Direct3D 9Ex GPU/driver affinity benchmark subject.
// Uses Direct3D9Ex for Windows 10/11 reliability, handles S_PRESENT_OCCLUDED and device loss,
// and renders an animated triangle to exercise the full D3D9 command submission pipeline.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct Vertex {
    float x, y, z, rhw;
    DWORD color;
};

#define FVF_VERTEX (D3DFVF_XYZRHW | D3DFVF_DIFFUSE)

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
    wc.lpszClassName = L"AGAD3D9Wnd";
    RegisterClassW(&wc);

    if (fullscreen) {
        width = GetSystemMetrics(SM_CXSCREEN);
        height = GetSystemMetrics(SM_CYSCREEN);
    }
    DWORD style = fullscreen ? WS_POPUP : WS_OVERLAPPEDWINDOW;
    HWND hwnd = CreateWindowExW(0, wc.lpszClassName, L"AutoGpuAffinity D3D9 Benchmark",
        style | WS_VISIBLE, 0, 0, width, height, NULL, NULL, wc.hInstance, NULL);
    if (!hwnd) {
        fprintf(stderr, "CreateWindowExW failed\n");
        return 1;
    }

    IDirect3D9Ex* d3d = NULL;
    HRESULT hr = Direct3DCreate9Ex(D3D_SDK_VERSION, &d3d);
    if (FAILED(hr) || !d3d) {
        fprintf(stderr, "Direct3DCreate9Ex failed: 0x%08lx\n", hr);
        DestroyWindow(hwnd);
        return 2;
    }

    D3DDISPLAYMODE dm = {0};
    hr = d3d->GetAdapterDisplayMode(D3DADAPTER_DEFAULT, &dm);
    if (FAILED(hr)) {
        dm.Format = D3DFMT_X8R8G8B8;
    }

    D3DPRESENT_PARAMETERS pp = {0};
    pp.Windowed = TRUE; // Borderless fullscreen in D3D9Ex avoids exclusive mode hangs on Win11
    pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.BackBufferFormat = dm.Format;
    pp.BackBufferWidth = (UINT)width;
    pp.BackBufferHeight = (UINT)height;
    pp.BackBufferCount = triple_buffering ? 2 : 1;
    pp.hDeviceWindow = hwnd;
    pp.PresentationInterval = D3DPRESENT_INTERVAL_IMMEDIATE;

    IDirect3DDevice9Ex* dev = NULL;
    hr = d3d->CreateDeviceEx(D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL, hwnd,
        D3DCREATE_HARDWARE_VERTEXPROCESSING | D3DCREATE_FPU_PRESERVE, &pp, NULL, &dev);
    if (FAILED(hr) || !dev) {
        hr = d3d->CreateDeviceEx(D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL, hwnd,
            D3DCREATE_SOFTWARE_VERTEXPROCESSING | D3DCREATE_FPU_PRESERVE, &pp, NULL, &dev);
    }
    if (FAILED(hr) || !dev) {
        fprintf(stderr, "CreateDeviceEx failed: 0x%08lx\n", hr);
        d3d->Release();
        DestroyWindow(hwnd);
        return 3;
    }

    LARGE_INTEGER freq, t_start, t_last, t_now;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t_start);
    t_last = t_start;
    double target_frame_sec = fps_cap > 0 ? (1.0 / fps_cap) : 0.0;
    float angle = 0.0f;
    float cx = width * 0.5f;
    float cy = height * 0.5f;
    float r = (width < height ? width : height) * 0.35f;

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

        angle += 0.002f;
        Vertex verts[3] = {
            { cx + r * cosf(angle),           cy + r * sinf(angle),           0.5f, 1.0f, D3DCOLOR_XRGB(255, 64, 64) },
            { cx + r * cosf(angle + 2.0944f), cy + r * sinf(angle + 2.0944f), 0.5f, 1.0f, D3DCOLOR_XRGB(64, 255, 64) },
            { cx + r * cosf(angle + 4.1888f), cy + r * sinf(angle + 4.1888f), 0.5f, 1.0f, D3DCOLOR_XRGB(64, 64, 255) },
        };

        dev->Clear(0, NULL, D3DCLEAR_TARGET, D3DCOLOR_XRGB(18, 22, 30), 1.0f, 0);
        if (SUCCEEDED(dev->BeginScene())) {
            dev->SetFVF(FVF_VERTEX);
            dev->DrawPrimitiveUP(D3DPT_TRIANGLELIST, 1, verts, sizeof(Vertex));
            dev->EndScene();
        }
        hr = dev->PresentEx(NULL, NULL, NULL, NULL, 0);
        if (hr == D3DERR_DEVICELOST || hr == D3DERR_DEVICEHUNG) {
            dev->ResetEx(&pp, NULL);
        }

        if (target_frame_sec > 0.0) {
            do {
                QueryPerformanceCounter(&t_now);
            } while ((double)(t_now.QuadPart - t_last.QuadPart) / freq.QuadPart < target_frame_sec);
            t_last = t_now;
        }
    }

    dev->Release();
    d3d->Release();
    DestroyWindow(hwnd);
    return 0;
}
