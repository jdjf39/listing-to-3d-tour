import unreal, sys
unreal.log("HELLO_UE " + unreal.SystemLibrary.get_engine_version())
for n in ("EditorAssetLibrary", "LevelSequence", "MoviePipelineQueueSubsystem", "InterchangeManager", "MoviePipelinePIEExecutor", "MoviePipelineEditorLibrary", "EditorLevelLibrary", "LevelEditorSubsystem", "MaterialEditingLibrary", "MovieGraphConfig"):
    unreal.log("HAS %s %s" % (n, hasattr(unreal, n)))
