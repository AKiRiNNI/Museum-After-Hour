import unreal

AUDIO_ROOT = "/Game/AfterHours/Audio"
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([AUDIO_ROOT], True)
eal = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)

def must_load(path):
    obj = eal.load_asset(path)
    if not obj:
        raise RuntimeError(f"Missing audio asset: {path}")
    return obj

# Load all already-built audio assets
sw_room_tone          = must_load(f"{AUDIO_ROOT}/Ambience/SW_AMB_MuseumHall_RoomTone")
sw_hvac               = must_load(f"{AUDIO_ROOT}/Ambience/SW_AMB_HVAC_AirConditioning")
sw_fluorescent        = must_load(f"{AUDIO_ROOT}/Ambience/SW_AMB_Fluorescent_Hum")
sw_machinery          = must_load(f"{AUDIO_ROOT}/Ambience/SW_AMB_Basement_Machinery")
sw_clock              = must_load(f"{AUDIO_ROOT}/Ambience/SW_AMB_Clock_Tick")
sw_creaks             = must_load(f"{AUDIO_ROOT}/Ambience/SW_AMB_Museum_Creaks")
sw_monster_steps_loop = must_load(f"{AUDIO_ROOT}/SFX/SW_SFX_MonsterFootsteps_Loop")

sc_player_foot = must_load(f"{AUDIO_ROOT}/Classes/SC_PlayerFootsteps")
sc_monster_sfx = must_load(f"{AUDIO_ROOT}/Classes/SC_MonsterSFX")
sc_amb_spatial = must_load(f"{AUDIO_ROOT}/Classes/SC_Ambience_Spatial")
sc_amb_global  = must_load(f"{AUDIO_ROOT}/Classes/SC_Ambience_Global")

re_grand    = must_load(f"{AUDIO_ROOT}/Reverb/RE_Museum_GrandHall")
re_gallery  = must_load(f"{AUDIO_ROOT}/Reverb/RE_Museum_Gallery")
re_small    = must_load(f"{AUDIO_ROOT}/Reverb/RE_Museum_SmallRoom")
re_staff    = must_load(f"{AUDIO_ROOT}/Reverb/RE_Museum_StaffTight")
re_basement = must_load(f"{AUDIO_ROOT}/Reverb/RE_Museum_ConcreteBasement")

sa_player_foot = must_load(f"{AUDIO_ROOT}/Attenuation/SA_PlayerFootsteps")
sa_monster_foot= must_load(f"{AUDIO_ROOT}/Attenuation/SA_MonsterFootsteps")
sa_hvac        = must_load(f"{AUDIO_ROOT}/Attenuation/SA_Ambience_HVAC")
sa_fluorescent = must_load(f"{AUDIO_ROOT}/Attenuation/SA_Ambience_Fluorescent")
sa_machinery   = must_load(f"{AUDIO_ROOT}/Attenuation/SA_Ambience_Machinery")
sa_clock       = must_load(f"{AUDIO_ROOT}/Attenuation/SA_Ambience_Clock")
sa_creaks      = must_load(f"{AUDIO_ROOT}/Attenuation/SA_Ambience_Creaks")

to_save = []

# 1. Update player footstep SoundCue
wood_cue_path = "/Game/Essential_Foosteps_SK/CUE/Wood/Footstep_Wood_Boots_Walk_1_Cue"
wood_cue = must_load(wood_cue_path)
wood_cue.set_editor_property("sound_class_object", sc_player_foot)
wood_cue.set_editor_property("attenuation_settings", sa_player_foot)
to_save.append(wood_cue_path)

# 2. Upgrade SA_MonsterGrowl & 25_Warning_Growl_Cue
sa_growl_path = "/Game/MonsterRoarsAndGrowls/wav/SA_MonsterGrowl"
sa_growl = must_load(sa_growl_path)
att = sa_growl.get_editor_property("attenuation")
att.set_editor_property("enable_reverb_send", True)
att.set_editor_property("reverb_send_method", unreal.ReverbSendMethod.LINEAR)
att.set_editor_property("reverb_wet_level_min", 0.40)
att.set_editor_property("reverb_wet_level_max", 0.98)
att.set_editor_property("reverb_distance_min", 350.0)
att.set_editor_property("reverb_distance_max", 3500.0)
att.set_editor_property("enable_occlusion", True)
att.set_editor_property("occlusion_low_pass_filter_frequency", 2200.0)
att.set_editor_property("occlusion_volume_attenuation", 0.55)
att.set_editor_property("occlusion_interpolation_time", 0.25)
att.set_editor_property("attenuate_with_lpf", True)
att.set_editor_property("lpf_radius_min", 1200.0)
att.set_editor_property("lpf_radius_max", 5000.0)
att.set_editor_property("lpf_frequency_at_max", 2200.0)
sa_growl.set_editor_property("attenuation", att)
to_save.append(sa_growl_path)

growl_cue_path = "/Game/MonsterRoarsAndGrowls/wav/25_Warning_Growl_Cue"
growl_cue = must_load(growl_cue_path)
growl_cue.set_editor_property("sound_class_object", sc_monster_sfx)
growl_cue.set_editor_property("attenuation_settings", sa_growl)
to_save.append(growl_cue_path)

# 3. Wire BP_AH_PlayerCharacter FootstepAudio -> SA_PlayerFootsteps + SC_PlayerFootsteps
player_bp_path = "/Game/AfterHours/Player/BP_AH_PlayerCharacter"
player_bp = must_load(player_bp_path)
for h in sds.k2_gather_subobject_data_for_blueprint(player_bp):
    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(
        unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
    )
    if obj and isinstance(obj, unreal.AudioComponent) and "FootstepAudio" in obj.get_name():
        obj.set_editor_property("allow_spatialization", True)
        obj.set_editor_property("override_attenuation", False)
        obj.set_editor_property("attenuation_settings", sa_player_foot)
        obj.set_editor_property("sound_class_override", sc_player_foot)
unreal.BlueprintEditorLibrary.compile_blueprint(player_bp)
to_save.append(player_bp_path)

# 4. Wire BP_Enemy: update EnemyAmbientAudio + add MonsterFootstepAudio
enemy_bp_path = "/Game/AfterHours/AI/Blueprints/AI/BP_Enemy"
enemy_bp = must_load(enemy_bp_path)
e_handles = sds.k2_gather_subobject_data_for_blueprint(enemy_bp)
root_handle = None
monster_foot_comp = None
for h in e_handles:
    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(
        unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
    )
    if not obj:
        continue
    if obj.get_name() == "CollisionCylinder" or (root_handle is None and isinstance(obj, unreal.CapsuleComponent)):
        root_handle = h
    if isinstance(obj, unreal.AudioComponent):
        if "EnemyAmbientAudio" in obj.get_name():
            obj.set_editor_property("sound_class_override", sc_monster_sfx)
            obj.set_editor_property("attenuation_settings", sa_growl)
        elif "MonsterFootstepAudio" in obj.get_name():
            monster_foot_comp = obj

if monster_foot_comp is None:
    params = unreal.AddNewSubobjectParams()
    params.set_editor_property("parent_handle", root_handle or e_handles[0])
    params.set_editor_property("new_class", unreal.AudioComponent)
    params.set_editor_property("blueprint_context", enemy_bp)
    new_handle, fail_reason = sds.add_new_subobject(params)
    if str(fail_reason):
        raise RuntimeError(f"Failed to add MonsterFootstepAudio: {fail_reason}")
    sds.rename_subobject(new_handle, unreal.Text("MonsterFootstepAudio"))
    monster_foot_comp = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(
        unreal.SubobjectDataBlueprintFunctionLibrary.get_data(new_handle)
    )

monster_foot_comp.set_editor_property("sound", sw_monster_steps_loop)
monster_foot_comp.set_editor_property("auto_activate", True)
monster_foot_comp.set_editor_property("allow_spatialization", True)
monster_foot_comp.set_editor_property("override_attenuation", False)
monster_foot_comp.set_editor_property("attenuation_settings", sa_monster_foot)
monster_foot_comp.set_editor_property("sound_class_override", sc_monster_sfx)
monster_foot_comp.set_editor_property("volume_multiplier", 0.90)
unreal.BlueprintEditorLibrary.compile_blueprint(enemy_bp)
to_save.append(enemy_bp_path)

# 5. Open L_Museum_Main if not already open, then populate AudioVolumes + AmbientSounds
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_editor_world()
if not world or world.get_name() != "L_Museum_Main":
    les.load_level("/Game/AfterHours/Maps/L_Museum_Main")
    world = ues.get_editor_world()

ws = world.get_world_settings()
dr = ws.get_editor_property("default_reverb_settings")
dr.set_editor_property("apply_reverb", True)
dr.set_editor_property("reverb_effect", re_gallery)
dr.set_editor_property("volume", 0.65)
dr.set_editor_property("fade_time", 0.8)
ws.set_editor_property("default_reverb_settings", dr)

for a in list(eas.get_all_level_actors()):
    lbl = a.get_actor_label()
    if lbl.startswith("AUD_Vol_") or lbl.startswith("AMB_"):
        eas.destroy_actor(a)

ZONE_ACOUSTICS = {
    "Z04_Atrium":          (re_grand,    0.92, 0.9, 10.0, 0.55, 2400.0),
    "Z07_CastCourt":       (re_grand,    0.90, 0.9, 10.0, 0.55, 2400.0),
    "Z12_NaturalHistory":  (re_grand,    0.88, 0.9, 10.0, 0.55, 2400.0),
    "Z05_Sculpture":       (re_grand,    0.88, 0.9, 10.0, 0.55, 2400.0),
    "Z02_Lobby":           (re_gallery,  0.80, 0.8, 12.0, 0.55, 2400.0),
    "Z06_Antiquities":     (re_gallery,  0.78, 0.8, 12.0, 0.55, 2400.0),
    "Z08_Portraits":       (re_gallery,  0.75, 0.8, 12.0, 0.55, 2400.0),
    "Z09_WhiteCube":       (re_gallery,  0.84, 0.8, 12.0, 0.50, 2200.0),
    "Z10_Reflection":      (re_gallery,  0.82, 0.8, 12.0, 0.55, 2400.0),
    "Z11a_Promenade":      (re_gallery,  0.82, 0.7, 14.0, 0.60, 2600.0),
    "Z11b_CrossGallery":   (re_gallery,  0.80, 0.7, 14.0, 0.60, 2600.0),
    "C01_WestArcade":      (re_gallery,  0.78, 0.7, 14.0, 0.60, 2600.0),
    "C02_EastArcade":      (re_gallery,  0.78, 0.7, 14.0, 0.60, 2600.0),
    "Z01_Vestibule":       (re_small,    0.72, 0.7, 16.0, 0.50, 2200.0),
    "Z13_Specimen":        (re_small,    0.70, 0.7, 16.0, 0.50, 2200.0),
    "C03_WestLink":        (re_small,    0.70, 0.6, 16.0, 0.55, 2400.0),
    "C04_EastLink":        (re_small,    0.70, 0.6, 16.0, 0.55, 2400.0),
    "Z03_Security":        (re_staff,    0.55, 0.6, 20.0, 0.45, 1800.0),
    "Z03b_StaffOffice":    (re_staff,    0.55, 0.6, 20.0, 0.45, 1800.0),
    "Z14_Restoration":     (re_staff,    0.60, 0.6, 18.0, 0.48, 2000.0),
    "Z15_Archives":        (re_staff,    0.58, 0.6, 18.0, 0.48, 2000.0),
    "Z16_ServiceSpine":    (re_staff,    0.65, 0.6, 18.0, 0.50, 2000.0),
    "S_A_StairA":          (re_basement, 0.88, 0.7, 22.0, 0.50, 2000.0),
    "S_B_StairB":          (re_basement, 0.88, 0.7, 22.0, 0.50, 2000.0),
    "Z17_Storage":         (re_basement, 0.86, 0.8, 16.0, 0.50, 2000.0),
    "Z18_Vault":           (re_basement, 0.90, 0.8, 18.0, 0.42, 1600.0),
    "Z19a_BsmtCorrS":      (re_basement, 0.84, 0.7, 18.0, 0.52, 2100.0),
    "Z19b_BsmtCorrN":      (re_basement, 0.84, 0.7, 18.0, 0.52, 2100.0),
    "Z19c_BsmtCorrNS":     (re_basement, 0.84, 0.7, 18.0, 0.52, 2100.0),
}

vol_count = 0
for a in list(eas.get_all_level_actors()):
    lbl = a.get_actor_label()
    if not lbl.startswith("ENV_ZoneBoundary_"):
        continue
    orig, ext = a.get_actor_bounds(False)
    zone_key = lbl.replace("ENV_ZoneBoundary_", "")
    re_obj, rev_vol, fade_t, prio, ext_vol, ext_lpf = ZONE_ACOUSTICS.get(
        zone_key, (re_gallery, 0.75, 0.8, 12.0, 0.55, 2400.0)
    )
    av = eas.spawn_actor_from_class(unreal.AudioVolume, orig)
    av.set_actor_scale3d(unreal.Vector(max(1.0, (ext.x + 25.0) / 100.0), max(1.0, (ext.y + 25.0) / 100.0), max(1.0, (ext.z + 10.0) / 100.0)))
    av.set_actor_label(f"AUD_Vol_{zone_key}")
    av.set_folder_path("Museum/_Audio/Volumes")
    av.set_editor_property("enabled", True)
    av.set_editor_property("priority", prio)

    rs = av.get_editor_property("settings")
    rs.set_editor_property("apply_reverb", True)
    rs.set_editor_property("reverb_effect", re_obj)
    rs.set_editor_property("volume", rev_vol)
    rs.set_editor_property("fade_time", fade_t)
    av.set_editor_property("settings", rs)

    iz = av.get_editor_property("ambient_zone_settings")
    iz.set_editor_property("interior_volume", 1.0)
    iz.set_editor_property("interior_time", 0.5)
    iz.set_editor_property("interior_lpf", 20000.0)
    iz.set_editor_property("interior_lpf_time", 0.4)
    iz.set_editor_property("exterior_volume", ext_vol)
    iz.set_editor_property("exterior_time", 0.6)
    iz.set_editor_property("exterior_lpf", ext_lpf)
    iz.set_editor_property("exterior_lpf_time", 0.5)
    av.set_editor_property("ambient_zone_settings", iz)
    vol_count += 1

def spawn_amb(label, loc, sound, volume, pitch=1.0, spatial=True, atten=None, sclass=None, folder="Museum/_Audio/Ambience"):
    act = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(*loc))
    act.set_actor_label(label)
    act.set_folder_path(folder)
    ac = act.audio_component
    ac.set_editor_property("sound", sound)
    ac.set_editor_property("auto_activate", True)
    ac.set_editor_property("volume_multiplier", volume)
    ac.set_editor_property("pitch_multiplier", pitch)
    ac.set_editor_property("allow_spatialization", spatial)
    ac.set_editor_property("override_attenuation", False)
    if atten is not None:
        ac.set_editor_property("attenuation_settings", atten)
    if sclass is not None:
        ac.set_editor_property("sound_class_override", sclass)

amb_count = 0
spawn_amb("AMB_Museum_Global_RoomTone", (0, 1500, 300), sw_room_tone, 0.22, 1.0, False, None, sc_amb_global)
amb_count += 1

for lbl, loc, vol, pit in [
    ("AMB_HVAC_Lobby",          (0, -850, 480),     0.42, 1.00),
    ("AMB_HVAC_Atrium_S",       (0, 700, 760),      0.46, 0.96),
    ("AMB_HVAC_Atrium_N",       (0, 2300, 760),     0.46, 1.03),
    ("AMB_HVAC_Sculpture",      (-3700, 3300, 620), 0.42, 0.98),
    ("AMB_HVAC_Antiquities",    (-3700, 5950, 480), 0.40, 1.02),
    ("AMB_HVAC_CastCourt",      (-3700, 8400, 720), 0.44, 0.94),
    ("AMB_HVAC_Portraits",      (3700, 3000, 440),  0.38, 1.04),
    ("AMB_HVAC_WhiteCube",      (3700, 5550, 520),  0.42, 1.01),
    ("AMB_HVAC_Reflection",     (3700, 8300, 480),  0.40, 0.97),
    ("AMB_HVAC_NaturalHistory", (1297, 7400, 330),  0.48, 0.99),
    ("AMB_HVAC_CrossGallery",   (0, 7950, 480),     0.40, 1.03),
    ("AMB_HVAC_Specimen",       (1050, 4350, 400),  0.38, 0.96),
]:
    spawn_amb(lbl, loc, sw_hvac, vol, pit, True, sa_hvac, sc_amb_spatial, "Museum/_Audio/Ambience/HVAC")
    amb_count += 1

for lbl, loc, vol, pit in [
    ("AMB_Fluorescent_Security",       (1700, -850, 300),  0.28, 1.00),
    ("AMB_Fluorescent_StaffOffice",    (-1700, -850, 300), 0.26, 0.99),
    ("AMB_Fluorescent_Restoration",    (-1350, 9000, 360), 0.28, 1.01),
    ("AMB_Fluorescent_Archives",       (975, 9350, 364),   0.30, 1.00),
    ("AMB_Fluorescent_ServiceSpine_W", (-600, 9950, 320),  0.28, 0.98),
    ("AMB_Fluorescent_ServiceSpine_E", (1325, 9950, 324),  0.32, 1.02),
    ("AMB_Fluorescent_WestLink",       (-1212, 3975, 344), 0.28, 1.01),
    ("AMB_Fluorescent_BsmtCorrS",      (500, 6975, -146),  0.32, 0.99),
]:
    spawn_amb(lbl, loc, sw_fluorescent, vol, pit, True, sa_fluorescent, sc_amb_spatial, "Museum/_Audio/Ambience/Fluorescent")
    amb_count += 1

for lbl, loc, vol, pit in [
    ("AMB_Machinery_Storage",   (-1750, 8700, -320), 0.44, 1.00),
    ("AMB_Machinery_Vault",     (-1750, 6950, -320), 0.42, 0.95),
    ("AMB_Machinery_StairA",    (-150, 9200, -320),  0.40, 1.03),
    ("AMB_Machinery_StairB",    (2100, 8700, -320),  0.40, 0.97),
    ("AMB_Machinery_BsmtCorrN", (800, 7925, -280),   0.38, 1.02),
]:
    spawn_amb(lbl, loc, sw_machinery, vol, pit, True, sa_machinery, sc_amb_spatial, "Museum/_Audio/Ambience/Basement")
    amb_count += 1

spawn_amb("AMB_Clock_Lobby",     (-1050, -73, 130), sw_clock, 0.62, 1.00, True, sa_clock, sc_amb_spatial, "Museum/_Audio/Ambience/Props")
spawn_amb("AMB_Clock_Portraits", (4650, 1823, 130), sw_clock, 0.62, 0.98, True, sa_clock, sc_amb_spatial, "Museum/_Audio/Ambience/Props")
amb_count += 2

for lbl, loc, vol, pit in [
    ("AMB_Creaks_Atrium",    (0, 1500, 800),      0.38, 1.00),
    ("AMB_Creaks_Sculpture", (-3700, 3300, 560),  0.38, 0.93),
    ("AMB_Creaks_CastCourt", (-3700, 8400, 720),  0.36, 1.07),
    ("AMB_Creaks_Storage",   (-1750, 8700, -240), 0.40, 0.89),
]:
    spawn_amb(lbl, loc, sw_creaks, vol, pit, True, sa_creaks, sc_amb_spatial, "Museum/_Audio/Ambience/Creaks")
    amb_count += 1

ok_count = sum(1 for p in to_save if eal.save_asset(p, only_if_is_dirty=False))
lvl_ok = les.save_current_level()
unreal.log(f"MUSEUM_AMBIENCE_APPLIED: volumes={vol_count}, ambient_sounds={amb_count}, assets_saved={ok_count}/{len(to_save)}, level_saved={lvl_ok}")
