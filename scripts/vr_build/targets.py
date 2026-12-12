"""One build/test catalogue shared by development scripts and release packaging.

Native adapters stay x86. Portable logic and IPC contracts run in both ABIs.
Add a test here, rather than copying compiler commands into several scripts.
"""
from dataclasses import dataclass
import os


MODULES = ("Camera", "Rendering", "Controls", "Settings", "Hands", "Weapons",
           "Interaction", "Reload", "Tracking", "IPC", "Launchers", "Integration")


@dataclass(frozen=True)
class Target:
    name: str
    modules: tuple
    sources: tuple = ()
    arch: str = "x86"
    flags: tuple = ("-Wall", "-Wextra", "-Werror")
    includes: tuple = ()
    link: tuple = ()
    hooks: bool = False
    output: str = ""  # Nonempty for package components; tests live in the cache.
    test: bool = False
    args: tuple = ()
    needs: tuple = ()
    copies: tuple = ()  # (artifact name, relative path in this test's fixture).
    assets: tuple = ()  # (repository path, relative path beside the artifact).
    exclusive: bool = False
    expected: int = 0
    verifier: str = ""
    verifier_inputs: tuple = ()  # Repository files read by a script test.
    requires_game: bool = False  # Read-only inspection of an installed executable.

    @property
    def include_paths(self):
        return ("src", *self.includes)


def catalogue():
    targets = {}

    def add(name, modules, sources=(), **kw):
        targets[name] = Target(name, tuple(modules.split()), tuple(sources), **kw)
        return name

    def portable(name, modules, sources, **kw):
        for arch in ("x86", "x64"):
            add(name + "." + arch, modules, sources, arch=arch, test=True, **kw)

    mh = ("vendor/minhook/include",)
    sdk = ("vendor",)
    ovr = sdk + (os.environ.get("VR_OCULUS_INCLUDE") or "tools/oculus-sdk/LibOVR/Include",)
    relaxed = ("-Wall", "-Wextra")
    openvr = (("vendor/openvr_api.dll", "openvr_api.dll"),)
    dxvk = tuple(("vendor/dxvk-x86/" + name, "renderer-dxvk-x86/" + name)
                 for name in ("d3d9.dll", "LICENSE", "provenance.json")) + tuple(
        ("vendor/d3d9on12-x86/" + name, "renderer-d3d9on12-x86/" + name)
        for name in ("d3d9.dll", "NOTICE.txt", "provenance.json"))
    # An explicit execution level also disables Windows' filename-based
    # installer detection (e.g. the installed.launcher-test fixture).
    invoker = ("-Wl,--Xlink=/manifest:embed",
               "-Wl,--Xlink=/manifestuac:level='asInvoker' uiAccess='false'")
    # Named subclass helpers and themed native controls require comctl32 v6.
    launcher_manifest = invoker + ("-Wl,--Xlink=/manifestdependency:type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' processorArchitecture='*' publicKeyToken='6595b64144ccf1df' language='*'",)
    add("camera.dll", "Camera Rendering Settings", (
        "src/game/camera/camera.cpp", "src/audio/audio_route.cpp", "src/common/vr_settings.cpp",
        "src/game/native_modifiers.cpp", "src/game/hud/aim_ui.cpp", "src/game/camera/camera_policy.cpp",
        "src/game/hud/inventory_weapon_visibility.cpp", "src/vr/meta_tracker.cpp", "src/render/d3d9_capture.cpp",
        "src/render/d3d9_wgc_capture.cpp", "src/render/bink_capture.cpp", "src/render/post_filter_temporal.cpp",
        "src/vr/vr_bridge.cpp",
        "src/render/stereo_snapshot.cpp", "src/game/hud/native_ui_draw.cpp", "src/game/hud/native_wrist_hud.cpp",
        "src/render/world_sprite_gpu.cpp", "src/render/world_billboard_native.cpp",
        "src/game/hud/grip_editor_ui.cpp", "src/game/hud/vr_context_ui_draw.cpp",
        "src/render/pickup_outline_native.cpp"), flags=relaxed,
        includes=ovr + mh, hooks=True,
        link=("-shared", "vendor/openvr_api.lib", "-lbcrypt", "-ladvapi32", "-ld3d9", "-lgdi32", "-lole32", "-luuid", "-ldsound"),
        output="BloodMoneyCamera.dll", assets=openvr)
    add("camera.launcher", "Launchers", ("src/launcher/launcher.cpp",), flags=relaxed,
        includes=sdk, link=("-municode", "vendor/openvr_api.lib", "-lbcrypt", "-ladvapi32"),
        output="LaunchCamera.exe", assets=openvr + dxvk)
    add("installed.launcher", "Launchers Settings", ("src/launcher/installed_launcher.cpp",), flags=relaxed,
        link=("-municode", "-mwindows", "-lbcrypt", "-luser32", "-lshell32", "-lgdi32", "-ladvapi32", "-lcomdlg32", "-lcomctl32", "-lole32") + launcher_manifest, output="BloodMoneyVR.exe",
        assets=(("Settings-BloodMoney-VR.cmd", "Settings-BloodMoney-VR.cmd"),
                ("Play-BloodMoney-VR.cmd", "Play-BloodMoney-VR.cmd")) + dxvk)
    add("installed.launcher-test.x86", "Launchers", ("tests/native/launcher/installed_launcher_test.cpp",), flags=relaxed,
        test=True, link=("-lbcrypt", "-luser32", "-lshell32", "-lgdi32", "-ladvapi32", "-lcomdlg32", "-lcomctl32", "-lole32") + launcher_manifest)
    add("settings.shared-adapter.x86", "Settings Launchers", ("tests/native/launcher/launcher_shared_adapter_test.cpp",),
        flags=relaxed, test=True, link=("-lbcrypt", "-luser32", "-lshell32", "-lgdi32", "-ladvapi32", "-lcomdlg32", "-lcomctl32", "-lole32") + launcher_manifest)
    add("settings.launcher-model.x86", "Settings Launchers", ("tests/native/launcher/launcher_settings_model_test.cpp",), test=True)
    portable("diagnostics.performance", "Camera Rendering Settings", ("tests/native/common/performance_log_test.cpp",), link=("-lbcrypt",))
    portable("controls.snap-turn", "Controls Hands Camera", ("tests/native/controls/snap_turn_test.cpp",))
    portable("render.renderer-switch", "Rendering Launchers Settings", ("tests/native/render/game_renderer_test.cpp",),
        link=("-lbcrypt", "-ladvapi32"),
        assets=(("vendor/dxvk-x86/d3d9.dll", "dxvk-test-d3d9.dll"),
                ("vendor/d3d9on12-x86/d3d9.dll", "on12-test-d3d9.dll"),
                ("vendor/dxvk-x86/LICENSE", "dxvk-test-LICENSE")))
    portable("render.wgc-ipc", "Rendering", ("tests/native/render/wgc_frame_ipc_test.cpp",))
    add("settings.launcher-connection.x86", "Settings Launchers", ("tests/native/launcher/launcher_connection_test.cpp",), test=True,
        link=("-lbcrypt", "-ladvapi32"))
    add("installer.hold.fixture", "Launchers", ("tests/native/launcher/installed_hold_fixture.cpp",),
        link=("-municode",) + invoker, output="HoldFixture.exe")
    add("camera.probe", "Tracking", ("src/vr/meta_probe.cpp", "src/vr/meta_tracker.cpp"),
        flags=relaxed, includes=ovr, link=("-municode", "-ladvapi32"), output="MetaHeadTracking.exe")
    add("vr.host", "Rendering", ("src/vr/vr_host.cpp",), arch="x64", flags=relaxed,
        includes=ovr, link=("-municode", "-ld3d11", "-ldxgi", "-luuid", "-ladvapi32"), output="MetaVRHost.exe")
    add("vr.openxr-host", "Rendering", ("src/vr/openxr_host.cpp",), arch="x64", flags=relaxed,
        includes=sdk, link=("-municode", "-ld3d11", "-ldxgi", "-lole32", "-luuid"), output="OpenXRVRHost.exe",
        assets=(("vendor/openxr_loader.dll", "openxr_loader.dll"),
                ("vendor/OPENXR-LICENSE", "OPENXR-LICENSE"),
                ("vendor/JSONCPP-LICENSE", "JSONCPP-LICENSE")))
    add("hands.dll", "Hands Controls Weapons Interaction Settings", (
        "src/game/hands/hands_dll.cpp", "src/game/hands/hands_game.cpp", "src/game/hands/hands_aim.cpp",
        "src/game/hands/hands_native_laser.cpp", "src/game/hands/hands_scope.cpp",
        "src/game/hands/hands_input.cpp", "src/game/hands/weapon_grip_editor.cpp") +
        (
        "src/game/interaction/interaction_runtime.cpp", "src/game/interaction/interaction_game.cpp",
        "src/game/interaction/interaction_logic.cpp", "src/game/interaction/body_grab.cpp",
        "src/game/interaction/native_body_disposal.cpp", "src/game/interaction/npc_loot.cpp",
        "src/game/interaction/prop_grab.cpp", "src/game/interaction/physical_melee.cpp",
        "src/game/interaction/melee_audio.cpp", "src/game/interaction/melee_debug_inventory.cpp",
        "src/game/interaction/native_hostage.cpp", "src/game/interaction/native_elevator.cpp",
        "src/game/interaction/native_context_menu.cpp", "src/game/interaction/independent_weapon.cpp",
        "src/game/interaction/independent_weapon_pair.cpp", "src/game/interaction/native_knife_throw.cpp"),
        flags=relaxed, includes=mh, hooks=True,
        link=("-shared", "-lbcrypt", "-ladvapi32", "-luser32", "-ldsound"), output="BloodMoneyHands.dll")
    add("hands.launcher", "Launchers", ("src/launcher/hands_launcher.cpp",), flags=relaxed,
        link=("-municode", "-lbcrypt"), output="LaunchHands.exe")
    add("touch.tracking", "Tracking", ("src/game/hands/hands_tracking_probe.cpp", "src/game/hands/hands_tracking.cpp"),
        includes=ovr, link=("-municode", "-ladvapi32"), output="MetaTouchTracking.exe")
    add("touch.input", "Controls Tracking", ("src/game/hands/hands_input_host.cpp", "src/game/hands/hands_input.cpp"),
        arch="x64", link=("-municode", "-luser32"), output="TouchInput.exe")
    add("hands.relay", "Tracking", ("src/game/hands/hands_relay.cpp",), arch="x64", includes=ovr + mh,
        hooks=True, link=("-shared", "-lshell32"), output="BloodMoneyHandsRelay64.dll")
    add("relay.launcher", "Tracking Launchers", ("src/launcher/hands_relay_launcher.cpp",), arch="x64",
        link=("-municode", "-ladvapi32"), output="HandsRelay.exe")
    add("reload.dll", "Reload Settings", (
        "src/game/reload/reload_dll.cpp", "src/game/reload/reload_game.cpp", "src/game/reload/reload_logic.cpp",
        "src/game/reload/reload_pose.cpp", "src/game/reload/reload_visual.cpp",
        "src/game/reload/native_magazine.cpp"),
        includes=mh, hooks=True, link=("-shared", "-lbcrypt", "-ld3d9", "-luser32", "-lgdi32", "-ldsound"),
        output="BloodMoneyReload.dll")
    add("reload.launcher", "Launchers", ("src/launcher/reload_launcher.cpp",),
        link=("-municode", "-lbcrypt", "-ladvapi32"), output="LaunchReload.exe")

    # Camera, renderer, settings, controls: separately selectable, without IK/reload fixtures.
    portable("profile.identity", "Launchers Camera Hands Interaction Reload", ("tests/native/profiles/profile_test.cpp",), link=("-lbcrypt",))
    portable("profile.runtime", "Launchers Camera Hands Interaction Reload", ("tests/native/profiles/game_runtime_test.cpp",), link=("-lbcrypt",))
    portable("profile.address", "Launchers Camera Hands Interaction Reload", ("tests/native/profiles/game_address_test.cpp",), link=("-lbcrypt",))
    portable("profile.layout", "Launchers Camera Hands Interaction Reload", ("tests/native/profiles/game_layout_test.cpp",), link=("-lbcrypt",))
    portable("profile.signature", "Launchers Camera Hands Interaction Reload", ("tests/native/profiles/game_signature_test.cpp",), link=("-lbcrypt",))
    add("profile.runtime-inspector", "Launchers", test=True, verifier="tests/tools/inspect-game-runtime_test.py")
    add("installer.payload", "Launchers", test=True, verifier="tests/tools/stage-installer_test.py")
    add("installer.public-release", "Launchers", test=True, verifier="tests/tools/stage-public-release_test.py")
    add("installer.openxr-package", "Launchers Rendering", test=True, verifier="tests/tools/test_openxr_package.py")
    add("installer.workflow", "Launchers", test=True, verifier="tests/tools/verify-installer-workflow.py")
    portable("controls.pouches", "Controls Interaction Reload", ("tests/native/game/pouch_controls_test.cpp",))
    portable("runtime.cost", "Interaction Hands", ("tests/native/common/runtime_cost_test.cpp",))
    portable("runtime.paths", "Launchers Camera Hands Reload", ("tests/native/common/runtime_paths_test.cpp",), exclusive=True)
    add("diagnostics.privacy", "Launchers Settings", test=True, verifier="tests/tools/diagnostics_test.py")
    portable("interaction.tools", "Interaction Controls", ("tests/native/interaction/immersive_tool_logic_test.cpp",))
    add("camera.math.x86", "Camera", ("tests/native/common/math_test.cpp",), test=True, flags=())
    add("camera.native-controls.x86", "Camera Controls", ("tests/native/controls/native_action_controls_test.cpp",), test=True)
    add("camera.scripted-view.x86", "Camera Rendering", ("tests/native/camera/scripted_camera_test.cpp",), test=True)
    add("camera.optic-render.x86", "Camera Rendering Weapons", ("tests/native/render/optic_render_test.cpp",), test=True)
    add("camera.finisher-view.x86", "Camera Rendering", ("tests/native/camera/finisher_view_test.cpp",), test=True)
    add("camera.traversal-view.x86", "Camera Rendering", ("tests/native/camera/traversal_view_test.cpp",), test=True)
    portable("render.bink-capture", "Camera Rendering", ("tests/native/render/bink_capture_test.cpp",))
    add("camera.body-visibility.x86", "Camera Rendering", ("tests/native/camera/body_action_visibility_test.cpp",), test=True)
    add("camera.inventory-visibility.x86", "Camera Rendering", ("tests/native/hud/inventory_weapon_visibility_test.cpp",), test=True, includes=mh, hooks=True)
    add("camera.firstperson-torso.x86", "Camera Rendering", ("tests/native/camera/firstperson_torso_test.cpp",), test=True)
    add("camera.native-sneak-idle.x86", "Camera Controls", ("tests/native/controls/native_sneak_idle_test.cpp",), test=True)
    portable("hands.torso-pose", "Hands Camera", ("tests/native/camera/torso_pose_test.cpp",))
    add("interaction.knife-native.x86", "Interaction", ("src/game/interaction/native_knife_throw.cpp", "tests/native/interaction/native_knife_throw_test.cpp"),
        test=True, includes=mh, hooks=True)
    add("interaction.context-discovery.x86", "Interaction", ("tests/native/interaction/native_body_disposal_perf_test.cpp",), test=True)
    add("interaction.body-grab.x86", "Interaction", ("tests/native/interaction/body_grab_test.cpp",), test=True)
    add("interaction.elevator-native.x86", "Interaction", ("tests/native/interaction/native_elevator_test.cpp",), test=True)
    portable("interaction.elevator", "Interaction Reload Camera", ("tests/native/camera/elevator_transport_test.cpp",))
    portable("interaction.throw-witness", "Interaction", ("tests/native/interaction/throw_witness_logic_test.cpp",))
    portable("interaction.prop-grab", "Interaction", ("tests/native/interaction/prop_grab_logic_test.cpp",))
    portable("hands.captive-pose", "Hands Interaction", ("tests/native/hands/hands_captive_pose_test.cpp",))
    portable("interaction.hostage", "Interaction", ("tests/native/interaction/hostage_logic_test.cpp",))
    add("interaction.context-menu.x86", "Interaction Controls Camera", ("tests/native/interaction/native_context_menu_test.cpp",), test=True, includes=mh, hooks=True)
    add("interaction.hostage-native.x86", "Interaction", ("tests/native/interaction/native_hostage_test.cpp",), test=True, includes=mh, hooks=True)
    add("interaction.prop-native.x86", "Interaction", ("tests/native/interaction/prop_grab_native_test.cpp",), test=True)
    portable("camera.requiem", "Camera Controls", ("tests/native/camera/requiem_test.cpp",))
    portable("camera.transitions", "Camera Controls Hands", ("tests/native/camera/view_transition_test.cpp",))
    portable("ui.policy", "Camera Rendering Controls", ("tests/native/hud/game_ui_test.cpp",))
    portable("render.ui-plane", "Camera Rendering", ("tests/native/hud/ui_plane_test.cpp",))
    add("render.ui-draw.x86", "Camera Rendering", ("tests/native/hud/native_ui_draw_test.cpp", "src/render/world_sprite_gpu.cpp"),
        test=True, includes=mh, hooks=True, link=("-ld3d9",))
    portable("camera.crouch", "Camera Controls", ("tests/native/controls/crouch_policy_test.cpp",))
    add("camera.policy.x86", "Camera", ("tests/native/camera/camera_policy_test.cpp",), test=True,
        flags=relaxed, includes=mh, hooks=True)
    for order in ("hands-first", "camera-first"):
        add("integration.native-hooks-" + order + ".x86", "Integration Camera Hands",
            ("tests/native/game/native_hook_coordination_test.cpp", "src/game/camera/camera_policy.cpp", "src/game/hands/hands_game.cpp"),
            test=True, includes=mh, hooks=True, args=(order,))
    add("render.post-filter.x86", "Rendering Camera", ("tests/native/render/post_filter_temporal_test.cpp",), test=True, includes=mh, hooks=True, link=("-Wl,--image-base,0x10000000,--disable-dynamicbase",))
    add("render.pipeline.x86", "Rendering", ("tests/native/render/frame_pipeline_test.cpp",), test=True)
    portable("render.capture-sizing", "Rendering", ("tests/native/render/capture_sizing_test.cpp",))
    add("render.world-sprite.x86", "Rendering Camera", ("tests/native/render/world_sprite_gpu_test.cpp", "src/render/world_sprite_gpu.cpp"),
        test=True, link=("-ld3d9", "-luser32"), exclusive=True)
    add("render.world-scatter.x86", "Rendering Camera", ("tests/native/render/world_scatter_gpu_test.cpp", "src/render/world_sprite_gpu.cpp"),
        test=True, link=("-ld3d9", "-luser32"), exclusive=True)
    portable("render.world-billboard", "Rendering Camera", ("tests/native/render/world_billboard_test.cpp",))
    add("render.world-billboard-native.x86", "Rendering Camera", ("tests/native/render/world_billboard_native_test.cpp",),
        test=True, includes=mh, hooks=True)
    add("render.capture.x86", "Rendering", ("tests/native/render/d3d9_capture_test.cpp",), test=True,
        includes=mh, hooks=True, link=("-ld3d9",))
    add("render.capture-live.x86", "Rendering", ("tests/native/render/d3d9_capture_live_test.cpp",), test=True,
        includes=mh, hooks=True, link=("-ld3d9", "-luser32"), exclusive=True)
    add("render.capture-dxvk.x86", "Rendering", ("tests/native/render/d3d9_capture_live_test.cpp",), test=True,
        includes=mh, hooks=True, link=("-ld3d9", "-luser32"), args=("--dxvk",), exclusive=True,
        assets=(("vendor/dxvk-x86/d3d9.dll", "dxvk-test-d3d9.dll"),))
    # Isolated research fixtures only. No On12 DLL is staged into a mod package
    # or installed beside a user's game by the normal renderer switch.
    add("render.on12-proxy.fixture", "", ("src/render/d3d9_on12_probe_proxy.cpp",),
        flags=("-Wall", "-Wextra", "-Werror", "-Wno-dll-attribute-on-redeclaration"),
        link=("-shared", "-Wl,--kill-at"))
    add("render.on12-capture.x86", "Rendering", ("tests/native/render/d3d9_capture_live_test.cpp",),
        test=True, includes=mh, hooks=True, link=("-ld3d9", "-luser32"), exclusive=True,
        needs=("render.on12-proxy.fixture",), args=("{artifact:render.on12-proxy.fixture}",))
    add("render.on12-consumer.x64", "", ("src/render/d3d9_on12_probe.cpp",), arch="x64",
        link=("-municode", "-ld3d11", "-ld3d12", "-ldxgi", "-luuid"))
    add("render.gpu-ring-consumer.x64", "", ("tests/native/render/gpu_frame_live_test.cpp",), arch="x64", flags=relaxed, includes=sdk,
        link=("-municode", "-ld3d11", "-ld3d12", "-ldxgi", "-lole32", "-luuid"))
    add("render.gpu-headless-host.x64", "", ("tests/native/render/gpu_frame_headless_host.cpp",), arch="x64", flags=relaxed, includes=sdk,
        link=("-municode", "-ld3d11", "-ldxgi", "-lole32", "-luuid"))
    add("render.gpu-ring.x86", "Rendering IPC", ("tests/native/render/gpu_frame_live_test.cpp",), test=True, includes=mh,
        link=("-municode", "-ld3d11", "-ld3d12", "-ldxgi", "-luuid"),
        needs=("render.gpu-ring-consumer.x64", "render.gpu-headless-host.x64"), exclusive=True, args=("{artifact:render.gpu-ring-consumer.x64}",))
    for mode in ("gpu", "cpu"):
        add("render.on12-transport-"+mode+".x86", "Rendering", ("src/render/d3d9_on12_probe.cpp",),
            test=True, link=("-municode", "-ld3d11", "-ld3d12", "-ldxgi", "-luuid"),
            needs=("render.on12-consumer.x64",), exclusive=True,
            args=("{artifact:render.on12-consumer.x64}", "96", "64", "30", mode))
    for fault in ("corrupt", "stall"):
        add("render.on12-reject-"+fault+".x86", "Rendering", ("src/render/d3d9_on12_probe.cpp",),
            test=True, link=("-municode", "-ld3d11", "-ld3d12", "-ldxgi", "-luuid"),
            needs=("render.on12-consumer.x64",), exclusive=True, expected=17,
            args=("{artifact:render.on12-consumer.x64}", "96", "64", "30", "gpu", fault))
    add("render.host.x64", "Rendering", ("tests/native/vr/vr_host_test.cpp",), test=True, arch="x64",
        flags=relaxed, includes=ovr, link=("-ld3d11", "-ldxgi", "-luuid", "-ladvapi32"), exclusive=True)
    add("render.openxr-host.x64", "Rendering", ("tests/native/vr/openxr_host_test.cpp",), test=True, arch="x64",
        flags=relaxed, includes=sdk, link=("-ld3d11", "-ldxgi", "-lole32", "-luuid"), exclusive=True)
    portable("runtime.backend", "Camera Tracking", ("tests/native/vr/vr_backend_test.cpp",), link=("-ladvapi32",))
    portable("audio.route", "Camera Settings Tracking", ("tests/native/audio/audio_route_test.cpp", "src/audio/audio_route.cpp"), link=("-lole32", "-luuid", "-ldsound"), exclusive=True)
    portable("ipc.audio-hint", "Camera Rendering IPC", ("tests/native/audio/audio_hint_test.cpp",))
    for arch in ("x86", "x64"):
        fixture="runtime.meta-fixture."+arch
        add(fixture, "", ("tests/native/vr/meta_runtime_fixture.cpp",), arch=arch, link=("-shared",))
        add("runtime.meta-loader."+arch, "Camera Tracking Rendering", ("tests/native/vr/meta_runtime_test.cpp",),
            arch=arch, test=True, link=("-ladvapi32",), needs=(fixture,), args=("{artifact:"+fixture+"}",))
    portable("runtime.tracking-reader", "Camera Tracking IPC", ("tests/native/vr/runtime_tracking_test.cpp",), link=("-ladvapi32",))
    add("settings.options.x86", "Settings Controls Reload", ("tests/native/game/vr_options_test.cpp",), test=True)
    add("settings.persistence.x86", "Settings", ("tests/native/common/vr_settings_test.cpp", "src/common/vr_settings.cpp"),
        test=True, link=("-ld3d9", "-lgdi32"), exclusive=True)
    portable("ipc.bridge", "IPC Rendering", ("tests/native/vr/vr_bridge_test.cpp",), includes=mh)
    add("ipc.transport-reader.x64", "", ("tests/native/vr/vr_ipc_transport_test.cpp",), arch="x64", includes=mh, link=("-municode",))
    add("ipc.transport.x86", "IPC Rendering", ("tests/native/vr/vr_ipc_transport_test.cpp",), test=True,
        link=("-municode",), includes=mh, needs=("ipc.transport-reader.x64",),
        args=("{artifact:ipc.transport-reader.x64}",), exclusive=True)
    portable("ipc.vr-math", "IPC Camera", ("tests/native/vr/vr_math_test.cpp",), flags=relaxed)

    # Hands/IK, weapon direction/grip/scopes, input mapping, native inventory adapters.
    portable("render.pickup-outline", "Interaction Rendering", ("tests/native/render/pickup_outline_math_test.cpp",))
    add("render.pickup-outline-cache.x86", "Rendering Camera Interaction", ("tests/native/render/pickup_outline_native_cache_test.cpp",),
        test=True, includes=mh, hooks=True, link=("-ld3d9",))
    portable("render.stereo-pose", "Rendering Camera Hands", ("tests/native/vr/stereo_pose_test.cpp",))
    portable("hands.surface-contact", "Hands Interaction", ("tests/native/hands/hand_contact_test.cpp",))
    add("render.pickup-outline-gpu.x86", "Interaction Rendering", ("tests/native/render/pickup_outline_render_test.cpp", "src/game/hud/native_ui_draw.cpp", "src/render/world_sprite_gpu.cpp"),
        test=True, hooks=True, includes=("vendor/minhook/include",), link=("-ld3d9", "-ld3dcompiler", "-luser32"), exclusive=True)
    for name, modules, source in (
        ("hands.body", "Hands Camera", "body_tracking_test"),
        ("hands.room-scale", "Hands Camera", "room_scale_test"),
        ("hands.math", "Hands", "hands_math_test"),
        ("weapons.grip", "Weapons Hands", "hands_weapon_grip_test"),
        ("weapons.scope-logic", "Weapons", "hands_scope_logic_test")):
        portable(name, modules, ("tests/native/hands/" + source + ".cpp",))
    portable("controls.input", "Controls", ("tests/native/hands/hands_input_test.cpp", "src/game/hands/hands_input.cpp"),
        link=("-luser32",), exclusive=True)
    portable("controls.lists", "Controls Interaction", ("tests/native/hands/hands_list_input_test.cpp", "src/game/hands/hands_input.cpp"),
        link=("-luser32",))
    portable("controls.menus", "Controls", ("tests/native/hands/hands_menu_input_test.cpp", "src/game/hands/hands_input.cpp"),
        link=("-luser32",))
    portable("tracking.decoder", "Tracking", ("tests/native/hands/hands_tracking_test.cpp",), includes=ovr)
    portable("controls.helper", "Controls IPC", ("tests/native/hands/hands_input_host_test.cpp", "src/game/hands/hands_input.cpp"),
        link=("-municode", "-luser32"), needs=("touch.input",),
        args=("{artifact:touch.input}",), exclusive=True)
    add("hands.game.x86", "Hands", ("tests/native/hands/hands_game_test.cpp", "src/game/hands/hands_game.cpp"),
        test=True, flags=("-Wall", "-Wextra", "-Werror", "-DHANDS_GAME_TEST"), includes=mh, hooks=True)
    add("weapons.scope-game.x86", "Weapons", ("tests/native/hands/hands_scope_game_test.cpp",),
        test=True, includes=mh, hooks=True)
    add("weapons.aim.x86", "Weapons", ("tests/native/hands/hands_aim_test.cpp", "src/game/hands/hands_aim.cpp", "src/game/hands/hands_native_laser.cpp"),
        test=True, flags=("-Wall", "-Wextra", "-Werror", "-DHANDS_AIM_TEST"), includes=mh,
        hooks=True, link=("-Wl,--image-base,0x10000000,--disable-dynamicbase",))
    add("weapons.native-laser.x86", "Weapons Rendering", ("tests/native/hands/hands_native_laser_test.cpp", "src/game/hands/hands_native_laser.cpp"),
        test=True, includes=mh, hooks=True)
    add("weapons.native-laser-profile", "Weapons Rendering", test=True,
        verifier="tests/native/hands/verify-native-laser.py", requires_game=True)
    add("weapons.crosshair.x86", "Weapons", ("tests/native/hud/aim_ui_test.cpp", "src/game/hud/aim_ui.cpp"),
        test=True, flags=relaxed, includes=mh, hooks=True,
        link=("-Wl,--image-base,0x400000,--disable-dynamicbase", "-ld3d9"))
    add("interaction.references.x86", "Interaction Hands", ("tests/native/interaction/native_reference_guard_test.cpp", "src/game/interaction/independent_weapon.cpp", "src/game/interaction/independent_weapon_pair.cpp"),
        test=True, includes=mh, hooks=True, link=("-lbcrypt", "-luser32"))
    portable("ui.context", "Interaction Camera", ("tests/native/hud/vr_context_ui_logic_test.cpp",))
    add("ui.native-context.x86", "Interaction Controls Camera", ("tests/native/game/native_context_actions_test.cpp",), test=True)
    portable("ui.pda-physics", "Interaction", ("tests/native/game/pda_physics_test.cpp",))
    add("ui.context-gpu.x86", "Camera Rendering", ("tests/native/hud/vr_context_ui_draw_test.cpp",), test=True,
        link=("-ld3d9", "-lgdi32"), exclusive=True)
    portable("interaction.logic", "Interaction", ("src/game/interaction/interaction_logic.cpp", "tests/native/interaction/interaction_logic_test.cpp"))
    add("interaction.melee-native.x86", "Interaction Weapons", ("tests/native/interaction/physical_melee_test.cpp",), test=True, includes=mh, hooks=True)
    add("interaction.npc-loot.x86", "Interaction", ("tests/native/interaction/npc_loot_test.cpp",), test=True)
    add("interaction.melee-inventory.x86", "Interaction", ("tests/native/interaction/melee_debug_inventory_test.cpp",), test=True)
    portable("interaction.melee-audio", "Interaction Weapons", ("tests/native/interaction/melee_audio_test.cpp",))
    add("interaction.stun-audio.x86", "Interaction Weapons", ("tests/native/interaction/melee_audio_playback_test.cpp",),
        test=True, link=("-ldsound", "-luser32"))
    portable("interaction.physical-melee", "Interaction Weapons", ("tests/native/interaction/physical_melee_logic_test.cpp",))
    portable("interaction.math", "Interaction", ("tests/native/interaction/interaction_math_test.cpp",))
    portable("interaction.scene-scan", "Interaction", ("tests/native/interaction/scene_item_scan_test.cpp",))
    portable("interaction.action-events", "Interaction", ("tests/native/interaction/native_action_events_test.cpp",))
    portable("interaction.throw", "Interaction Weapons", ("tests/native/interaction/throw_motion_test.cpp",))
    add("interaction.game.x86", "Interaction", ("src/game/interaction/interaction_game.cpp", "src/game/interaction/independent_weapon.cpp", "src/game/interaction/independent_weapon_pair.cpp", "tests/native/interaction/interaction_game_test.cpp"),
        test=True, flags=("-Wall", "-Wextra", "-Werror", "-DINTERACTION_GAME_TEST", "-DINTERACTION_DROP_GUARD_TEST"), includes=mh, hooks=True, link=("-lbcrypt", "-luser32"))
    add("interaction.independent-weapon.x86", "Interaction Weapons", ("tests/native/interaction/independent_weapon_test.cpp",), test=True)
    add("interaction.independent-pair.x86", "Interaction Weapons", ("tests/native/interaction/independent_weapon_pair_test.cpp",), test=True)
    add("interaction.runtime.x86", "Interaction", ("src/game/interaction/interaction_runtime.cpp",
        "src/game/interaction/interaction_logic.cpp", "tests/native/interaction/interaction_runtime_test.cpp", "src/game/hands/weapon_grip_editor.cpp"), test=True, flags=("-DINTERACTION_RUNTIME_TEST",), link=("-luser32",))

    portable("weapons.grip-profile", "Weapons Hands Settings", ("tests/native/hands/weapon_grip_profile_test.cpp",))
    portable("weapons.grip-tuning", "Weapons Hands Settings", ("tests/native/hands/weapon_grip_tuning_test.cpp",))
    portable("weapons.grip-editor", "Weapons Controls Settings", ("tests/native/hands/weapon_grip_editor_test.cpp", "src/game/hands/weapon_grip_editor.cpp"))

    # Physical reload remains selectable independently of the stable button path.
    portable("reload.logic", "Reload", ("src/game/reload/reload_logic.cpp", "tests/native/reload/reload_logic_test.cpp"))
    portable("reload.button", "Reload Controls", ("tests/native/reload/reload_button_test.cpp",))
    portable("reload.cartridges", "Reload", ("src/game/reload/reload_logic.cpp", "tests/native/reload/physical_cartridges_test.cpp"))
    portable("reload.magazines", "Reload", ("tests/native/reload/physical_magazines_test.cpp", "src/game/reload/reload_logic.cpp"))
    portable("reload.casings", "Reload", ("tests/native/reload/casing_flight_test.cpp",))
    portable("reload.wave", "Reload", ("tests/native/reload/reload_wave_test.cpp",))
    add("reload.configuration.x86", "Reload Settings", ("tests/native/reload/reload_configuration_test.cpp",), test=True)
    add("reload.native-magazine.x86", "Reload", ("tests/native/reload/native_magazine_test.cpp",), test=True)
    add("reload.native-animation.x86", "Reload", ("tests/native/reload/native_reload_animation_test.cpp",), test=True)
    portable("reload.pose", "Reload", ("src/game/reload/reload_pose.cpp", "src/game/reload/reload_logic.cpp", "tests/native/reload/reload_pose_test.cpp"))
    portable("reload.bootstrap", "Reload IPC", ("tests/native/reload/reload_bootstrap_test.cpp",))
    add("reload.game.x86", "Reload", ("src/game/reload/reload_game.cpp", "tests/native/reload/reload_game_test.cpp"), test=True,
        flags=("-Wall", "-Wextra", "-Werror", "-DRELOAD_GAME_TEST"), includes=mh, hooks=True,
        link=("-Wl,--image-base,0x400000,--disable-dynamicbase", "-lbcrypt"))
    add("reload.visual.x86", "Reload Rendering", ("src/game/reload/reload_visual.cpp", "tests/native/reload/reload_visual_test.cpp"),
        test=True, includes=mh, hooks=True, link=("-ld3d9", "-lgdi32", "-luser32"), exclusive=True)
    add("reload.runtime.x86", "Reload Integration", ("tests/native/reload/reload_runtime_test.cpp", "src/game/reload/reload_logic.cpp",
        "src/game/reload/reload_pose.cpp", "src/game/reload/reload_visual.cpp", "src/game/reload/native_magazine.cpp"), test=True, includes=mh, hooks=True,
        link=("-lbcrypt", "-ld3d9", "-luser32", "-lgdi32", "-ldsound"), exclusive=True)
    add("integration.ownership.fixture", "", ("tests/native/interaction/ownership_module_fixture.cpp",), link=("-shared",))
    add("integration.ownership.x86", "Integration", ("src/game/interaction/interaction_runtime.cpp", "src/game/interaction/interaction_logic.cpp", "src/game/hands/weapon_grip_editor.cpp",
        "tests/native/integration/vr_integration_test.cpp", "src/game/reload/reload_logic.cpp", "src/game/reload/reload_pose.cpp",
        "src/game/reload/reload_visual.cpp", "src/game/reload/native_magazine.cpp"), test=True, includes=mh, hooks=True,
        link=("-lbcrypt", "-ld3d9", "-luser32", "-lgdi32", "-ldsound"), needs=("integration.ownership.fixture",),
        copies=(("integration.ownership.fixture", "BloodMoneyHands.dll"),
                ("integration.ownership.fixture", "BloodMoneyReload.dll")), args=("{fixture}",), exclusive=True)
    add("integration.camera-export.x86", "Integration", ("tests/native/integration/camera_export_test.cpp",), test=True,
        link=("-municode",), needs=("camera.dll",),
        args=("{artifact:camera.dll}",), exclusive=True)

    # Process/loader fixtures get their own directories and run in a serial lane.
    add("launcher.fixture", "", ("tests/native/launcher/launcher_module_fixture.cpp",), flags=relaxed, link=("-shared",))
    add("launchers.camera-modules.x86", "Launchers", ("tests/native/launcher/launcher_module_test.cpp",), test=True,
        flags=relaxed, includes=sdk, link=("-municode", "vendor/openvr_api.lib", "-lbcrypt", "-ladvapi32"), assets=openvr,
        needs=("launcher.fixture",), copies=(("launcher.fixture", "expected/BloodMoneyHands.dll"),
        ("launcher.fixture", "old/BloodMoneyHands.dll")), args=("{fixture}/expected/BloodMoneyHands.dll",
        "{fixture}/old/BloodMoneyHands.dll"), exclusive=True)
    add("launchers.reload-modules.x86", "Launchers", ("tests/native/launcher/reload_launcher_test.cpp",), test=True,
        link=("-municode", "-lbcrypt", "-ladvapi32"), needs=("launcher.fixture",),
        copies=tuple(("launcher.fixture", p) for p in ("expected/BloodMoneyCamera.dll", "expected/BloodMoneyHands.dll",
            "expected/BloodMoneyReload.dll", "other/BloodMoneyCamera.dll", "other/BloodMoneyHands.dll")),
        args=("{fixture}/expected", "{fixture}/other"), exclusive=True)
    for name, binary, modules in (("camera", "camera.launcher", "Launchers"),
                                  ("reload", "reload.launcher", "Launchers Reload"),
                                  ("relay", "relay.launcher", "Launchers Tracking")):
        add("launchers." + name + "-self", modules, test=True, needs=(binary,), args=("--self-test",), exclusive=True)
    add("tracking.runtime.fixture", "", ("tests/native/hands/hands_relay_runtime_fixture.cpp",), arch="x64", includes=ovr, link=("-shared",))
    add("tracking.relay.x64", "Tracking IPC", ("tests/native/hands/hands_relay_test.cpp",), arch="x64", test=True,
        includes=ovr, link=("-municode",), needs=("tracking.runtime.fixture", "hands.relay"),
        copies=(("tracking.runtime.fixture", "LibOVRRT64_1.dll"),),
        args=("{fixture}/LibOVRRT64_1.dll", "{artifact:hands.relay}", "--pid", "{pid}"), exclusive=True)
    add("tracking.lifecycle.x86", "Tracking IPC", ("tests/native/hands/hands_ipc_test.cpp",), test=True,
        link=("-municode",), needs=("touch.tracking",), args=("{artifact:touch.tracking}",), exclusive=True)
    add("tracking.help", "Tracking", test=True, needs=("touch.tracking",), args=("--help",), exclusive=True)
    add("tracking.invalid-pid", "Tracking", test=True, needs=("touch.tracking",),
        args=("--serve", "0"), expected=64, exclusive=True)
    add("recording.view", "Integration", test=True, verifier="tests/tools/test_record_vr.py")
    add("render.brightness", "Rendering", test=True, verifier="tests/tools/test_vr_brightness.py")
    add("interaction.native-exe", "Interaction", test=True, requires_game=True,
        verifier="tests/native/interaction/verify-native.py", verifier_inputs=(
            "src/game/interaction/native_context_menu.cpp", "src/game/interaction/interaction_game.cpp",
            "src/game/interaction/prop_grab.cpp", "src/game/interaction/native_hostage.cpp",
            "src/game/interaction/physical_melee.cpp", "src/game/interaction/melee_debug_inventory.cpp",
            "src/game/interaction/native_elevator.cpp", "src/game/interaction/item_policy.hpp",
            "src/game/interaction/independent_weapon.cpp", "src/game/interaction/independent_weapon_pair.cpp",
            "src/game/interaction/native_knife_throw.cpp"))
    add("reload.native-exe", "Reload", test=True, requires_game=True,
        verifier="tests/native/reload/verify-native.py", verifier_inputs=(
            "src/game/reload/reload_game.cpp", "src/game/reload/native_magazine.cpp"))
    return targets
