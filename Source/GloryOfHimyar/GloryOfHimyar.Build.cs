using UnrealBuildTool;
using System.IO;

public class GloryOfHimyar : ModuleRules
{
    public GloryOfHimyar(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(new string[] {
            "Core",
            "CoreUObject",
            "Engine",
            "InputCore",
            "EnhancedInput",
            "UMG"
        });

        string CoreIncludePath = Path.Combine(ModuleDirectory, "..", "GloryOfHimyarCore", "include");
        PublicIncludePaths.Add(CoreIncludePath);
    }
}
