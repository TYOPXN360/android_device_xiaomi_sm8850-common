#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

import os

from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.fixups_lib import (
    lib_fixup_remove,
    lib_fixups,
    lib_fixups_user_type,
)
from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)

namespace_imports = [
    'device/xiaomi/sm8850-common',
    'hardware/qcom-caf/sm8850',
    'hardware/qcom-caf/wlan',
    'hardware/xiaomi',
    'vendor/qcom/opensource/commonsys/display',
    'vendor/qcom/opensource/commonsys-intf/display',
    'vendor/qcom/opensource/dataservices',
]


def lib_fixup_odm_suffix(lib: str, partition: str, *args, **kwargs):
    return f'{lib}_odm' if partition in ('odm', 'vendor') else None


def lib_fixups_from_odm_duplicates(*file_lists: str):
    fixups: lib_fixups_user_type = {}
    for file_list in file_lists:
        with open(file_list) as f:
            for line in f:
                line = line.strip()
                if ';MODULE_SUFFIX=_odm' not in line:
                    continue
                src = line.split('|', 1)[0].split(';', 1)[0]
                basename = os.path.basename(src)
                if basename.endswith('.so'):
                    fixups[basename[:-3]] = lib_fixup_odm_suffix
    return fixups


def lib_fixup_vendor_suffix(lib: str, partition: str, *args, **kwargs):
    return f'{lib}_{partition}' if partition == 'vendor' else None


_device_dir = os.path.dirname(os.path.abspath(__file__))

lib_fixups: lib_fixups_user_type = {
    **lib_fixups,
    **lib_fixups_from_odm_duplicates(
        os.path.join(_device_dir, 'proprietary-files.txt'),
    ),
    (
        'vendor.qti.ImsRtpService-V2-ndk',
        'vendor.qti.diaghal-V1-ndk',
        'vendor.qti.qccsyshal_aidl-V1-ndk',
        'vendor.qti.qccvndhal_aidl-V1-ndk',
    ): lib_fixup_vendor_suffix,
    (
        'libcamxcommonutils',
        'libframemaster',
        'libmialgo',
    ): lib_fixup_remove,
}

blob_fixups: blob_fixups_user_type = {
    # vppservice opens the NSP FastRPC node at boot, but vendor_qdsp_device is
    # guarded by a neverallow in device/qcom/sepolicy_vndr (stock has no
    # exception for it either), so the service SIGSEGVs on every boot. Its rc
    # ships a documented switch for exactly this case: start only on demand.
    'vendor/etc/init/vppservice.rc': blob_fixup()
        .regex_replace('# disabled', 'disabled'),
    'system_ext/etc/init/qspa_system.rc': blob_fixup()
        .regex_replace(r'\$\{ro\.boot\.vendor\.qspa:-default\}', 'default'),
    'vendor/etc/audio/sku_canoe/audio_effects_config.xml': blob_fixup()
        .regex_replace(
            r'(\n(\s*)<library name="misoundfx".*\n)',
            r'\1\2<library name="musiclight" path="libmusiclightaidl.so"/>\n',
        )
        .regex_replace(
            r'(\n(\s*)<effect name="misoundfx".*\n)',
            r'\1\2<effect name="musiclight" library="musiclight" uuid="7e1bef4c-45d6-4672-8070-25a8a4d230a7" type="1a8feafc-486d-4fea-9e19-9a5f583f1c91"/>\n',
        ),
    (
        'vendor/lib64/libVoiceSdk.so',
        'vendor/lib64/libcapiv2uvvendor.so',
        'vendor/lib64/liblistensoundmodel2vendor.so',
    ): blob_fixup()
        .replace_needed('libtensorflowlite_c.so', 'libtensorflowlite_c_vendor.so'),
    (
        'odm/bin/hw/vendor.xiaomi.sensor.citsensorservice.aidl',
        'odm/lib64/hw/displayfeature.default.so',
        'odm/lib64/libmiXmlParser.so',
        'vendor/bin/hw/audiohalservice.qti',
        'vendor/bin/hw/vendor.qti.hardware.display.composer-service',
        'vendor/lib64/hw/libaudioeffecthal.qti.so',
        'vendor/lib64/libaudiocloudctrl.so',
        'vendor/lib64/libdemura_oem_plugin.so',
        'vendor/lib64/libxlog.so',
        'vendor/lib64/soundfx/libquasar.so',
        'vendor/lib64/hw/libaudiocorehal.qti.so',
        'vendor/lib64/libsdmcore.so',
    ): blob_fixup()
        .replace_needed('libtinyxml2.so', 'libtinyxml2-v36.so'),
    # patchelf 0.18 (the extract_utils default) relocates this blob's program
    # header table to a vaddr inconsistent with its LOAD segments; bionic then
    # rejects it with "missing PT_DYNAMIC". 0.9 patches it correctly.
    'vendor/lib64/libsdmclient.so': blob_fixup()
        .patchelf_version('0_9')
        .replace_needed('libtinyxml2.so', 'libtinyxml2-v36.so'),
     (
       'odm/lib64/hw/displayfeature.default.so',
       'odm/lib64/libadaptivehdr.so',
       'odm/lib64/libcolortempmode.so',
       'odm/lib64/libdither.so',
       'odm/lib64/libdynamicelvss.so',
       'odm/lib64/libflatmode.so',
       'odm/lib64/libhistprocess.so',
       'odm/lib64/libmiBrightness.so',
       'odm/lib64/libmiSensorCtrl.so',
       'odm/lib64/libpaperMode.so',
       'odm/lib64/librhytheyecare.so',
       'odm/lib64/libsdr2hdr.so',
       'odm/lib64/libsre.so',
       'odm/lib64/libtruetone.so',
       'odm/lib64/libvideomode.so',
     ): blob_fixup()
        .replace_needed('android.hardware.sensors-V2-ndk.so','android.hardware.sensors-V3-ndk.so'),
    (
       'odm/bin/hw/vendor.xiaomi.sensor.citsensorservice.aidl',
       # Built against android.hardware.graphics.common V6.
       'vendor/lib64/libdolbyui.so',
     ): blob_fixup()
        .replace_needed('android.hardware.graphics.common-V6-ndk.so','android.hardware.graphics.common-V7-ndk.so'),
    (
        'vendor/lib64/libqcodec2_core.so',
    ): blob_fixup()
        .replace_needed('android.hardware.graphics.common-V5-ndk.so', 'android.hardware.graphics.common-V7-ndk.so'),
    (
        'vendor/bin/hw/vendor.qti.media.c2@1.0-service',
        'vendor/bin/hw/vendor.qti.media.c2audio@1.0-service',
    ): blob_fixup()
        .replace_needed('android.hardware.media.c2-V1-ndk.so', 'android.hardware.media.c2-V2-ndk.so'),
    (
        'vendor/lib64/libaudioserviceexampleimpl.so',
    ): blob_fixup()
        .add_needed('libaudioutils_shim.so')
        .add_needed('libbluetooth_audio_session_aidl_shim.so'),
    (
        'vendor/etc/seccomp_policy/syshealthmon.policy'
    ): blob_fixup()
        .add_line_if_missing('lseek: 1'),
    'system_ext/lib64/libwfdmmsrc_system.so': blob_fixup()
        .replace_needed('libaudioclient.so', 'libaudiobase.so'),
    'system_ext/lib64/libwfdservice.so': blob_fixup()
        .add_needed('libaudiobase.so')
        .replace_needed('android.media.audio.common.types-V4-cpp.so', 'android.media.audio.common.types-V6-cpp.so'),
}  # fmt: skip

module = ExtractUtilsModule(
    'sm8850-common',
    'xiaomi',
    blob_fixups=blob_fixups,
    lib_fixups=lib_fixups,
    namespace_imports=namespace_imports,
)

if __name__ == '__main__':
    utils = ExtractUtils.device(module)
    utils.run()
