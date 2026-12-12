#include "bink_capture.hpp"
#include "game/profile/game_address.hpp"
#include "vr/vr_bridge.hpp"
#include <windows.h>
#include "MinHook.h"

namespace BinkCapture {
namespace {
using Copy = int (__stdcall*)(void*, void*, int, unsigned, unsigned, unsigned, unsigned);
Copy originalCopy=nullptr;
bool (*captureEnabled)()=nullptr;
std::uint64_t (*allocateFrameId)()=nullptr;
const std::atomic<unsigned long>* lastD3DFrameTick=nullptr;
std::atomic<unsigned long> lastTick{0}, width{0}, height{0};
std::atomic<unsigned long> copies{0}, frames{0}, rejected{0}, flags{0};
std::atomic<std::uint64_t> lastId{0};
std::atomic<bool> installed{false};

int __stdcall CopyHook(void* movie, void* pixels, int pitch, unsigned rows,
                       unsigned x, unsigned y, unsigned format) {
    const auto caller=reinterpret_cast<std::uintptr_t>(__builtin_return_address(0));
    const auto exe=reinterpret_cast<std::uintptr_t>(GetModuleHandleW(nullptr));
    const int result=originalCopy(movie,pixels,pitch,rows,x,y,format);
    ++copies;
    flags=format;
    const DWORD now=GetTickCount();
    if(!pixels||!UseFrame(captureEnabled(),VRBridge::Ready(),now,lastD3DFrameTick->load(),
                          caller==GameAddress::At(exe,0x19A890))) return result;

    unsigned dimensions[2]{};
    SIZE_T got=0;
    Region region{};
    if(!ReadProcessMemory(GetCurrentProcess(),movie,dimensions,sizeof(dimensions),&got)||
       got!=sizeof(dimensions)||!Layout(dimensions[0],dimensions[1],pitch,rows,x,y,format,region)){
        ++rejected;
        return result;
    }

    VRIPC::EyeMetadata metadata{};
    metadata.width=region.width;
    metadata.height=region.height;
    metadata.stride=region.width*4;
    metadata.tick=now;
    metadata.frameId=allocateFrameId();
    metadata.poseValid=VRIPC::kUiFrame;
    width=region.width;
    height=region.height;
    lastId=metadata.frameId;
    const auto* source=static_cast<const std::uint8_t*>(pixels)+region.offset;
    if(VRBridge::Publish(0,metadata,source,region.stride,true)&&
       VRBridge::Publish(1,metadata,source,region.stride,true)){
        ++frames;
        lastTick=now;
    }else{
        ++rejected;
    }
    return result;
}
}

bool Install(bool (*enabled)(), std::uint64_t (*nextFrameId)(), const std::atomic<unsigned long>& lastD3DFrame) {
    const auto module=GetModuleHandleW(L"binkw32.dll");
    if(!module) return false;
    const auto copy=GetProcAddress(module,"_BinkCopyToBuffer@28");
    if(!copy) return false;
    captureEnabled=enabled;
    allocateFrameId=nextFrameId;
    lastD3DFrameTick=&lastD3DFrame;
    installed=MH_CreateHook(reinterpret_cast<void*>(copy),reinterpret_cast<void*>(&CopyHook),
                            reinterpret_cast<void**>(&originalCopy))==MH_OK&&
              MH_EnableHook(reinterpret_cast<void*>(copy))==MH_OK;
    return installed.load();
}

unsigned long LastFrameTick() {
    return lastTick.load();
}

Stats Snapshot() {
    return {lastId.load(),lastTick.load(),width.load(),height.load(),copies.load(),frames.load(),
            rejected.load(),flags.load(),installed.load()};
}
}
