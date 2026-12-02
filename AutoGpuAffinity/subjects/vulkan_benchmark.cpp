// Minimal self-contained Vulkan GPU/driver affinity benchmark subject.
// Dynamically loads vulkan-1.dll so no Vulkan SDK headers or import libs are required.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define VKAPI_PTR __stdcall

typedef uint32_t VkFlags;
typedef uint32_t VkBool32;
typedef uint64_t VkDeviceSize;
typedef struct VkInstance_T* VkInstance;
typedef struct VkPhysicalDevice_T* VkPhysicalDevice;
typedef struct VkDevice_T* VkDevice;
typedef struct VkQueue_T* VkQueue;
typedef struct VkSemaphore_T* VkSemaphore;
typedef struct VkFence_T* VkFence;
typedef struct VkCommandPool_T* VkCommandPool;
typedef struct VkCommandBuffer_T* VkCommandBuffer;
typedef struct VkSurfaceKHR_T* VkSurfaceKHR;
typedef struct VkSwapchainKHR_T* VkSwapchainKHR;
typedef struct VkImage_T* VkImage;

#define VK_SUCCESS 0
#define VK_SUBOPTIMAL_KHR 1000001003
#define VK_ERROR_OUT_OF_DATE_KHR (-1000001004)
#define VK_TRUE 1
#define VK_FALSE 0
#define VK_STRUCTURE_TYPE_APPLICATION_INFO 0
#define VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO 1
#define VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO 2
#define VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO 3
#define VK_STRUCTURE_TYPE_SUBMIT_INFO 4
#define VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO 9
#define VK_STRUCTURE_TYPE_FENCE_CREATE_INFO 8
#define VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO 39
#define VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO 40
#define VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO 42
#define VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER 45
#define VK_STRUCTURE_TYPE_WIN32_SURFACE_CREATE_INFO_KHR 1000009000
#define VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR 1000001000
#define VK_STRUCTURE_TYPE_PRESENT_INFO_KHR 1000001001
#define VK_QUEUE_GRAPHICS_BIT 0x00000001
#define VK_FORMAT_B8G8R8A8_UNORM 44
#define VK_COLOR_SPACE_SRGB_NONLINEAR_KHR 0
#define VK_PRESENT_MODE_IMMEDIATE_KHR 0
#define VK_PRESENT_MODE_MAILBOX_KHR 1
#define VK_PRESENT_MODE_FIFO_KHR 2
#define VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT 0x00000010
#define VK_IMAGE_USAGE_TRANSFER_DST_BIT 0x00000002
#define VK_SHARING_MODE_EXCLUSIVE 0
#define VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR 0x00000001
#define VK_SURFACE_TRANSFORM_IDENTITY_BIT_KHR 0x00000001
#define VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT 0x00000002
#define VK_COMMAND_BUFFER_LEVEL_PRIMARY 0
#define VK_FENCE_CREATE_SIGNALED_BIT 0x00000001
#define VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT 0x00000001
#define VK_PIPELINE_STAGE_TRANSFER_BIT 0x00001000
#define VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT 0x00002000
#define VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT 0x00000400
#define VK_IMAGE_LAYOUT_UNDEFINED 0
#define VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL 7
#define VK_IMAGE_LAYOUT_PRESENT_SRC_KHR 1000001002
#define VK_ACCESS_TRANSFER_WRITE_BIT 0x00001000
#define VK_IMAGE_ASPECT_COLOR_BIT 0x00000001
#define VK_QUEUE_FAMILY_IGNORED (~0U)
#define VK_API_VERSION_1_0 ((1 << 22) | (0 << 12) | 0)

struct VkApplicationInfo {
    int sType; const void* pNext; const char* pApplicationName; uint32_t applicationVersion;
    const char* pEngineName; uint32_t engineVersion; uint32_t apiVersion;
};
struct VkInstanceCreateInfo {
    int sType; const void* pNext; VkFlags flags; const VkApplicationInfo* pApplicationInfo;
    uint32_t enabledLayerCount; const char* const* ppEnabledLayerNames;
    uint32_t enabledExtensionCount; const char* const* ppEnabledExtensionNames;
};
struct VkWin32SurfaceCreateInfoKHR {
    int sType; const void* pNext; VkFlags flags; HINSTANCE hinstance; HWND hwnd;
};
struct VkQueueFamilyProperties {
    VkFlags queueFlags; uint32_t queueCount; uint32_t timestampValidBits;
    struct { uint32_t width, height, depth; } minImageTransferGranularity;
};
struct VkDeviceQueueCreateInfo {
    int sType; const void* pNext; VkFlags flags; uint32_t queueFamilyIndex;
    uint32_t queueCount; const float* pQueuePriorities;
};
struct VkDeviceCreateInfo {
    int sType; const void* pNext; VkFlags flags; uint32_t queueCreateInfoCount;
    const VkDeviceQueueCreateInfo* pQueueCreateInfos; uint32_t enabledLayerCount;
    const char* const* ppEnabledLayerNames; uint32_t enabledExtensionCount;
    const char* const* ppEnabledExtensionNames; const void* pEnabledFeatures;
};
struct VkSurfaceCapabilitiesKHR {
    uint32_t minImageCount, maxImageCount;
    struct { uint32_t width, height; } currentExtent, minImageExtent, maxImageExtent;
    uint32_t maxImageArrayLayers; VkFlags supportedTransforms; int currentTransform;
    VkFlags supportedCompositeAlpha; VkFlags supportedUsageFlags;
};
struct VkSurfaceFormatKHR { int format; int colorSpace; };
struct VkSwapchainCreateInfoKHR {
    int sType; const void* pNext; VkFlags flags; VkSurfaceKHR surface;
    uint32_t minImageCount; int imageFormat; int imageColorSpace;
    struct { uint32_t width, height; } imageExtent; uint32_t imageArrayLayers;
    VkFlags imageUsage; int imageSharingMode; uint32_t queueFamilyIndexCount;
    const uint32_t* pQueueFamilyIndices; int preTransform; int compositeAlpha;
    int presentMode; VkBool32 clipped; VkSwapchainKHR oldSwapchain;
};
struct VkCommandPoolCreateInfo {
    int sType; const void* pNext; VkFlags flags; uint32_t queueFamilyIndex;
};
struct VkCommandBufferAllocateInfo {
    int sType; const void* pNext; VkCommandPool commandPool; int level; uint32_t commandBufferCount;
};
struct VkCommandBufferBeginInfo {
    int sType; const void* pNext; VkFlags flags; const void* pInheritanceInfo;
};
struct VkSemaphoreCreateInfo { int sType; const void* pNext; VkFlags flags; };
struct VkFenceCreateInfo { int sType; const void* pNext; VkFlags flags; };
struct VkImageSubresourceRange {
    VkFlags aspectMask; uint32_t baseMipLevel, levelCount, baseArrayLayer, layerCount;
};
struct VkImageMemoryBarrier {
    int sType; const void* pNext; VkFlags srcAccessMask, dstAccessMask;
    int oldLayout, newLayout; uint32_t srcQueueFamilyIndex, dstQueueFamilyIndex;
    VkImage image; VkImageSubresourceRange subresourceRange;
};
union VkClearColorValue { float float32[4]; int32_t int32[4]; uint32_t uint32[4]; };
struct VkSubmitInfo {
    int sType; const void* pNext; uint32_t waitSemaphoreCount; const VkSemaphore* pWaitSemaphores;
    const VkFlags* pWaitDstStageMask; uint32_t commandBufferCount; const VkCommandBuffer* pCommandBuffers;
    uint32_t signalSemaphoreCount; const VkSemaphore* pSignalSemaphores;
};
struct VkPresentInfoKHR {
    int sType; const void* pNext; uint32_t waitSemaphoreCount; const VkSemaphore* pWaitSemaphores;
    uint32_t swapchainCount; const VkSwapchainKHR* pSwapchains; const uint32_t* pImageIndices;
    int* pResults;
};

typedef void* (VKAPI_PTR *PFN_vkGetInstanceProcAddr)(VkInstance, const char*);
typedef int (VKAPI_PTR *PFN_vkCreateInstance)(const VkInstanceCreateInfo*, const void*, VkInstance*);
typedef void (VKAPI_PTR *PFN_vkDestroyInstance)(VkInstance, const void*);
typedef int (VKAPI_PTR *PFN_vkEnumeratePhysicalDevices)(VkInstance, uint32_t*, VkPhysicalDevice*);
typedef void (VKAPI_PTR *PFN_vkGetPhysicalDeviceQueueFamilyProperties)(VkPhysicalDevice, uint32_t*, VkQueueFamilyProperties*);
typedef int (VKAPI_PTR *PFN_vkCreateWin32SurfaceKHR)(VkInstance, const VkWin32SurfaceCreateInfoKHR*, const void*, VkSurfaceKHR*);
typedef void (VKAPI_PTR *PFN_vkDestroySurfaceKHR)(VkInstance, VkSurfaceKHR, const void*);
typedef int (VKAPI_PTR *PFN_vkGetPhysicalDeviceSurfaceSupportKHR)(VkPhysicalDevice, uint32_t, VkSurfaceKHR, VkBool32*);
typedef int (VKAPI_PTR *PFN_vkGetPhysicalDeviceSurfaceCapabilitiesKHR)(VkPhysicalDevice, VkSurfaceKHR, VkSurfaceCapabilitiesKHR*);
typedef int (VKAPI_PTR *PFN_vkGetPhysicalDeviceSurfaceFormatsKHR)(VkPhysicalDevice, VkSurfaceKHR, uint32_t*, VkSurfaceFormatKHR*);
typedef int (VKAPI_PTR *PFN_vkGetPhysicalDeviceSurfacePresentModesKHR)(VkPhysicalDevice, VkSurfaceKHR, uint32_t*, int*);
typedef int (VKAPI_PTR *PFN_vkCreateDevice)(VkPhysicalDevice, const VkDeviceCreateInfo*, const void*, VkDevice*);
typedef void (VKAPI_PTR *PFN_vkDestroyDevice)(VkDevice, const void*);
typedef void (VKAPI_PTR *PFN_vkGetDeviceQueue)(VkDevice, uint32_t, uint32_t, VkQueue*);
typedef int (VKAPI_PTR *PFN_vkCreateSwapchainKHR)(VkDevice, const VkSwapchainCreateInfoKHR*, const void*, VkSwapchainKHR*);
typedef void (VKAPI_PTR *PFN_vkDestroySwapchainKHR)(VkDevice, VkSwapchainKHR, const void*);
typedef int (VKAPI_PTR *PFN_vkGetSwapchainImagesKHR)(VkDevice, VkSwapchainKHR, uint32_t*, VkImage*);
typedef int (VKAPI_PTR *PFN_vkCreateCommandPool)(VkDevice, const VkCommandPoolCreateInfo*, const void*, VkCommandPool*);
typedef void (VKAPI_PTR *PFN_vkDestroyCommandPool)(VkDevice, VkCommandPool, const void*);
typedef int (VKAPI_PTR *PFN_vkAllocateCommandBuffers)(VkDevice, const VkCommandBufferAllocateInfo*, VkCommandBuffer*);
typedef int (VKAPI_PTR *PFN_vkBeginCommandBuffer)(VkCommandBuffer, const VkCommandBufferBeginInfo*);
typedef int (VKAPI_PTR *PFN_vkEndCommandBuffer)(VkCommandBuffer);
typedef void (VKAPI_PTR *PFN_vkCmdPipelineBarrier)(VkCommandBuffer, VkFlags, VkFlags, VkFlags, uint32_t, const void*, uint32_t, const void*, uint32_t, const VkImageMemoryBarrier*);
typedef void (VKAPI_PTR *PFN_vkCmdClearColorImage)(VkCommandBuffer, VkImage, int, const VkClearColorValue*, uint32_t, const VkImageSubresourceRange*);
typedef int (VKAPI_PTR *PFN_vkCreateSemaphore)(VkDevice, const VkSemaphoreCreateInfo*, const void*, VkSemaphore*);
typedef void (VKAPI_PTR *PFN_vkDestroySemaphore)(VkDevice, VkSemaphore, const void*);
typedef int (VKAPI_PTR *PFN_vkCreateFence)(VkDevice, const VkFenceCreateInfo*, const void*, VkFence*);
typedef void (VKAPI_PTR *PFN_vkDestroyFence)(VkDevice, VkFence, const void*);
typedef int (VKAPI_PTR *PFN_vkWaitForFences)(VkDevice, uint32_t, const VkFence*, VkBool32, uint64_t);
typedef int (VKAPI_PTR *PFN_vkResetFences)(VkDevice, uint32_t, const VkFence*);
typedef int (VKAPI_PTR *PFN_vkAcquireNextImageKHR)(VkDevice, VkSwapchainKHR, uint64_t, VkSemaphore, VkFence, uint32_t*);
typedef int (VKAPI_PTR *PFN_vkQueueSubmit)(VkQueue, uint32_t, const VkSubmitInfo*, VkFence);
typedef int (VKAPI_PTR *PFN_vkQueuePresentKHR)(VkQueue, const VkPresentInfoKHR*);
typedef int (VKAPI_PTR *PFN_vkDeviceWaitIdle)(VkDevice);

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

    HMODULE vkdll = LoadLibraryW(L"vulkan-1.dll");
    if (!vkdll) { fprintf(stderr, "Failed to load vulkan-1.dll\n"); return 10; }

    auto vkGetInstanceProcAddr = (PFN_vkGetInstanceProcAddr)GetProcAddress(vkdll, "vkGetInstanceProcAddr");
    auto vkCreateInstance = (PFN_vkCreateInstance)vkGetInstanceProcAddr(NULL, "vkCreateInstance");
    if (!vkCreateInstance) { fprintf(stderr, "Failed to resolve vkCreateInstance\n"); return 11; }

    const char* inst_exts[] = { "VK_KHR_surface", "VK_KHR_win32_surface" };
    VkApplicationInfo app_info = { VK_STRUCTURE_TYPE_APPLICATION_INFO, NULL, "AutoGpuAffinity-Vulkan", 1, "AGA", 1, VK_API_VERSION_1_0 };
    VkInstanceCreateInfo inst_ci = { VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, NULL, 0, &app_info, 0, NULL, 2, inst_exts };
    VkInstance instance = NULL;
    if (vkCreateInstance(&inst_ci, NULL, &instance) != VK_SUCCESS) {
        fprintf(stderr, "vkCreateInstance failed\n");
        return 12;
    }

    #define LOAD_INST(fn) auto fn = (PFN_##fn)vkGetInstanceProcAddr(instance, #fn)
    LOAD_INST(vkDestroyInstance);
    LOAD_INST(vkEnumeratePhysicalDevices);
    LOAD_INST(vkGetPhysicalDeviceQueueFamilyProperties);
    LOAD_INST(vkCreateWin32SurfaceKHR);
    LOAD_INST(vkDestroySurfaceKHR);
    LOAD_INST(vkGetPhysicalDeviceSurfaceSupportKHR);
    LOAD_INST(vkGetPhysicalDeviceSurfaceCapabilitiesKHR);
    LOAD_INST(vkGetPhysicalDeviceSurfaceFormatsKHR);
    LOAD_INST(vkGetPhysicalDeviceSurfacePresentModesKHR);
    LOAD_INST(vkCreateDevice);
    LOAD_INST(vkDestroyDevice);
    LOAD_INST(vkGetDeviceQueue);
    LOAD_INST(vkCreateSwapchainKHR);
    LOAD_INST(vkDestroySwapchainKHR);
    LOAD_INST(vkGetSwapchainImagesKHR);
    LOAD_INST(vkCreateCommandPool);
    LOAD_INST(vkDestroyCommandPool);
    LOAD_INST(vkAllocateCommandBuffers);
    LOAD_INST(vkBeginCommandBuffer);
    LOAD_INST(vkEndCommandBuffer);
    LOAD_INST(vkCmdPipelineBarrier);
    LOAD_INST(vkCmdClearColorImage);
    LOAD_INST(vkCreateSemaphore);
    LOAD_INST(vkDestroySemaphore);
    LOAD_INST(vkCreateFence);
    LOAD_INST(vkDestroyFence);
    LOAD_INST(vkWaitForFences);
    LOAD_INST(vkResetFences);
    LOAD_INST(vkAcquireNextImageKHR);
    LOAD_INST(vkQueueSubmit);
    LOAD_INST(vkQueuePresentKHR);
    LOAD_INST(vkDeviceWaitIdle);

    WNDCLASSW wc = {0};
    wc.lpfnWndProc = WndProc;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = L"AGAVulkanWnd";
    RegisterClassW(&wc);

    DWORD style = fullscreen ? WS_POPUP : WS_OVERLAPPEDWINDOW;
    if (fullscreen) {
        width = GetSystemMetrics(SM_CXSCREEN);
        height = GetSystemMetrics(SM_CYSCREEN);
    }
    HWND hwnd = CreateWindowExW(0, wc.lpszClassName, L"AutoGpuAffinity Vulkan Benchmark",
        style | WS_VISIBLE, 0, 0, width, height, NULL, NULL, wc.hInstance, NULL);
    if (!hwnd) { fprintf(stderr, "CreateWindowExW failed\n"); return 13; }

    VkWin32SurfaceCreateInfoKHR surf_ci = { VK_STRUCTURE_TYPE_WIN32_SURFACE_CREATE_INFO_KHR, NULL, 0, wc.hInstance, hwnd };
    VkSurfaceKHR surface = NULL;
    if (vkCreateWin32SurfaceKHR(instance, &surf_ci, NULL, &surface) != VK_SUCCESS) {
        fprintf(stderr, "vkCreateWin32SurfaceKHR failed\n"); return 14;
    }

    uint32_t gpu_count = 0;
    vkEnumeratePhysicalDevices(instance, &gpu_count, NULL);
    if (gpu_count == 0) { fprintf(stderr, "No Vulkan physical devices\n"); return 15; }
    VkPhysicalDevice phys_devs[16];
    if (gpu_count > 16) gpu_count = 16;
    vkEnumeratePhysicalDevices(instance, &gpu_count, phys_devs);
    VkPhysicalDevice phys = phys_devs[0];

    uint32_t qf_count = 0;
    vkGetPhysicalDeviceQueueFamilyProperties(phys, &qf_count, NULL);
    VkQueueFamilyProperties qfs[32];
    if (qf_count > 32) qf_count = 32;
    vkGetPhysicalDeviceQueueFamilyProperties(phys, &qf_count, qfs);

    uint32_t gfx_qf = UINT32_MAX;
    for (uint32_t i = 0; i < qf_count; ++i) {
        VkBool32 present_ok = VK_FALSE;
        vkGetPhysicalDeviceSurfaceSupportKHR(phys, i, surface, &present_ok);
        if ((qfs[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) && present_ok) {
            gfx_qf = i;
            break;
        }
    }
    if (gfx_qf == UINT32_MAX) { fprintf(stderr, "No graphics+present queue family\n"); return 16; }

    float prio = 1.0f;
    VkDeviceQueueCreateInfo q_ci = { VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, NULL, 0, gfx_qf, 1, &prio };
    const char* dev_exts[] = { "VK_KHR_swapchain" };
    VkDeviceCreateInfo dev_ci = { VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, NULL, 0, 1, &q_ci, 0, NULL, 1, dev_exts, NULL };
    VkDevice device = NULL;
    if (vkCreateDevice(phys, &dev_ci, NULL, &device) != VK_SUCCESS) {
        fprintf(stderr, "vkCreateDevice failed\n"); return 17;
    }
    VkQueue queue = NULL;
    vkGetDeviceQueue(device, gfx_qf, 0, &queue);

    VkSurfaceCapabilitiesKHR caps;
    vkGetPhysicalDeviceSurfaceCapabilitiesKHR(phys, surface, &caps);
    uint32_t img_count = triple_buffering ? 3 : 2;
    if (img_count < caps.minImageCount) img_count = caps.minImageCount;
    if (caps.maxImageCount > 0 && img_count > caps.maxImageCount) img_count = caps.maxImageCount;

    uint32_t fmt_count = 0;
    vkGetPhysicalDeviceSurfaceFormatsKHR(phys, surface, &fmt_count, NULL);
    VkSurfaceFormatKHR fmts[32];
    if (fmt_count > 32) fmt_count = 32;
    vkGetPhysicalDeviceSurfaceFormatsKHR(phys, surface, &fmt_count, fmts);
    int chosen_fmt = fmt_count > 0 ? fmts[0].format : VK_FORMAT_B8G8R8A8_UNORM;
    int chosen_cs = fmt_count > 0 ? fmts[0].colorSpace : VK_COLOR_SPACE_SRGB_NONLINEAR_KHR;
    for (uint32_t i = 0; i < fmt_count; ++i) {
        if (fmts[i].format == VK_FORMAT_B8G8R8A8_UNORM) {
            chosen_fmt = fmts[i].format;
            chosen_cs = fmts[i].colorSpace;
            break;
        }
    }

    uint32_t pm_count = 0;
    vkGetPhysicalDeviceSurfacePresentModesKHR(phys, surface, &pm_count, NULL);
    int pms[16];
    if (pm_count > 16) pm_count = 16;
    vkGetPhysicalDeviceSurfacePresentModesKHR(phys, surface, &pm_count, pms);
    int present_mode = VK_PRESENT_MODE_FIFO_KHR;
    for (uint32_t i = 0; i < pm_count; ++i) {
        if (pms[i] == VK_PRESENT_MODE_IMMEDIATE_KHR) { present_mode = VK_PRESENT_MODE_IMMEDIATE_KHR; break; }
        if (pms[i] == VK_PRESENT_MODE_MAILBOX_KHR) { present_mode = VK_PRESENT_MODE_MAILBOX_KHR; }
    }

    uint32_t ext_w = (caps.currentExtent.width != UINT32_MAX) ? caps.currentExtent.width : (uint32_t)width;
    uint32_t ext_h = (caps.currentExtent.height != UINT32_MAX) ? caps.currentExtent.height : (uint32_t)height;

    VkSwapchainCreateInfoKHR sc_ci = {
        VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR, NULL, 0, surface, img_count,
        chosen_fmt, chosen_cs, { ext_w, ext_h }, 1,
        VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT,
        VK_SHARING_MODE_EXCLUSIVE, 0, NULL,
        caps.currentTransform ? caps.currentTransform : VK_SURFACE_TRANSFORM_IDENTITY_BIT_KHR,
        VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR, present_mode, VK_TRUE, NULL
    };
    VkSwapchainKHR swapchain = NULL;
    if (vkCreateSwapchainKHR(device, &sc_ci, NULL, &swapchain) != VK_SUCCESS) {
        fprintf(stderr, "vkCreateSwapchainKHR failed\n"); return 18;
    }

    uint32_t sc_img_count = 0;
    vkGetSwapchainImagesKHR(device, swapchain, &sc_img_count, NULL);
    VkImage sc_images[8];
    if (sc_img_count > 8) sc_img_count = 8;
    vkGetSwapchainImagesKHR(device, swapchain, &sc_img_count, sc_images);

    VkCommandPoolCreateInfo cp_ci = { VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, NULL, VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, gfx_qf };
    VkCommandPool pool = NULL;
    vkCreateCommandPool(device, &cp_ci, NULL, &pool);

    VkCommandBufferAllocateInfo cb_ai = { VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, NULL, pool, VK_COMMAND_BUFFER_LEVEL_PRIMARY, sc_img_count };
    VkCommandBuffer cmds[8];
    vkAllocateCommandBuffers(device, &cb_ai, cmds);

    for (uint32_t i = 0; i < sc_img_count; ++i) {
        VkCommandBufferBeginInfo bi = { VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO, NULL, 0, NULL };
        vkBeginCommandBuffer(cmds[i], &bi);
        VkImageSubresourceRange range = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1 };
        VkImageMemoryBarrier b1 = {
            VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, NULL, 0, VK_ACCESS_TRANSFER_WRITE_BIT,
            VK_IMAGE_LAYOUT_UNDEFINED, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
            VK_QUEUE_FAMILY_IGNORED, VK_QUEUE_FAMILY_IGNORED, sc_images[i], range
        };
        vkCmdPipelineBarrier(cmds[i], VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, NULL, 0, NULL, 1, &b1);
        VkClearColorValue cc;
        cc.float32[0] = (float)(i % 3) * 0.25f + 0.1f;
        cc.float32[1] = 0.25f;
        cc.float32[2] = 0.5f;
        cc.float32[3] = 1.0f;
        vkCmdClearColorImage(cmds[i], sc_images[i], VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, &cc, 1, &range);
        VkImageMemoryBarrier b2 = {
            VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, NULL, VK_ACCESS_TRANSFER_WRITE_BIT, 0,
            VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, VK_IMAGE_LAYOUT_PRESENT_SRC_KHR,
            VK_QUEUE_FAMILY_IGNORED, VK_QUEUE_FAMILY_IGNORED, sc_images[i], range
        };
        vkCmdPipelineBarrier(cmds[i], VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, 0, 0, NULL, 0, NULL, 1, &b2);
        vkEndCommandBuffer(cmds[i]);
    }

    VkSemaphoreCreateInfo sem_ci = { VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO, NULL, 0 };
    VkFenceCreateInfo fnc_ci = { VK_STRUCTURE_TYPE_FENCE_CREATE_INFO, NULL, VK_FENCE_CREATE_SIGNALED_BIT };
    VkSemaphore img_avail = NULL, render_done = NULL;
    VkFence in_flight = NULL;
    vkCreateSemaphore(device, &sem_ci, NULL, &img_avail);
    vkCreateSemaphore(device, &sem_ci, NULL, &render_done);
    vkCreateFence(device, &fnc_ci, NULL, &in_flight);

    LARGE_INTEGER freq, t_start, t_last, t_now;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t_start);
    t_last = t_start;
    double target_frame_sec = fps_cap > 0 ? (1.0 / fps_cap) : 0.0;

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

        vkWaitForFences(device, 1, &in_flight, VK_TRUE, UINT64_MAX);
        vkResetFences(device, 1, &in_flight);

        uint32_t idx = 0;
        int res = vkAcquireNextImageKHR(device, swapchain, UINT64_MAX, img_avail, NULL, &idx);
        if (res != VK_SUCCESS && res != VK_SUBOPTIMAL_KHR) break;

        VkFlags wait_stage = VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;
        VkSubmitInfo sub = { VK_STRUCTURE_TYPE_SUBMIT_INFO, NULL, 1, &img_avail, &wait_stage, 1, &cmds[idx], 1, &render_done };
        vkQueueSubmit(queue, 1, &sub, in_flight);

        VkPresentInfoKHR pres = { VK_STRUCTURE_TYPE_PRESENT_INFO_KHR, NULL, 1, &render_done, 1, &swapchain, &idx, NULL };
        vkQueuePresentKHR(queue, &pres);

        if (target_frame_sec > 0.0) {
            do {
                QueryPerformanceCounter(&t_now);
            } while ((double)(t_now.QuadPart - t_last.QuadPart) / freq.QuadPart < target_frame_sec);
            t_last = t_now;
        }
    }

    vkDeviceWaitIdle(device);
    vkDestroyFence(device, in_flight, NULL);
    vkDestroySemaphore(device, render_done, NULL);
    vkDestroySemaphore(device, img_avail, NULL);
    vkDestroyCommandPool(device, pool, NULL);
    vkDestroySwapchainKHR(device, swapchain, NULL);
    vkDestroyDevice(device, NULL);
    vkDestroySurfaceKHR(instance, surface, NULL);
    vkDestroyInstance(instance, NULL);
    DestroyWindow(hwnd);
    FreeLibrary(vkdll);
    return 0;
}
