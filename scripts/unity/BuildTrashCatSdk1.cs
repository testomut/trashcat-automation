// Editor-only build script for an AltTester Unity SDK 1.8.2 build of TrashCat (Windows).
// Copied into TrashCat/Assets/Editor by scripts/build_trashcat_windows_sdk1.sh; it replaces the game's
// BuildTrashCat.cs only for this build, because that file is written against the SDK 2.x API.
// It mirrors BuildTrashCat.WindowsBuildFromCommandLine: same scenes, player settings and development build.
// Game code is not changed. SDK 1.8.2 runs in Server mode: the game itself listens on ALTTESTER_PORT.
using System;
using Altom.AltTester;
using Altom.AltTesterEditor;
using UnityEditor;
using UnityEngine;

public class BuildTrashCatSdk1
{
    static readonly string[] Scenes =
    {
        "Assets/Scenes/Main.unity",
        "Assets/Scenes/Shop.unity",
        "Assets/Scenes/Start.unity",
    };

    public static void WindowsBuildFromCommandLine()
    {
        try
        {
            const BuildTargetGroup group = BuildTargetGroup.Standalone;
            PlayerSettings.companyName = "Altom";
            PlayerSettings.productName = "TrashCat";
            PlayerSettings.bundleVersion = DateTimeOffset.Now.ToUnixTimeSeconds().ToString();
            PlayerSettings.SetApplicationIdentifier(group, "com.Altom.TrashCat");
            PlayerSettings.SetApiCompatibilityLevel(group, ApiCompatibilityLevel.NET_4_6);
            PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            AltBuilder.AddAltTesterInScriptingDefineSymbolsGroup(group);

            var settings = new AltInstrumentationSettings { InstrumentationMode = AltInstrumentationMode.Server };
            var port = Environment.GetEnvironmentVariable("ALTTESTER_PORT");
            if (!string.IsNullOrEmpty(port)) settings.AltTesterPort = int.Parse(port);
            settings.ShowPopUp = false;

            AltBuilder.InsertAltInScene(Scenes[0], settings);

            var options = new BuildPlayerOptions
            {
                scenes = Scenes,
                locationPathName = "TrashCatBuild/TrashCat.exe",
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.Development,
            };
            var report = BuildPipeline.BuildPlayer(options);
            AltBuilder.RemoveAltTesterFromScriptingDefineSymbols(group);

            // totalErrors also counts editor log errors (e.g. Unity Hub licensing-client messages), so judge by result.
            if (report.summary.result == UnityEditor.Build.Reporting.BuildResult.Succeeded)
            {
                Debug.Log("BuildTrashCatSdk1: Build succeeded! AltTester port " + settings.AltTesterPort);
                EditorApplication.Exit(0);
            }
            else
            {
                Debug.LogError("BuildTrashCatSdk1: Build failed! " + report.summary.result);
                EditorApplication.Exit(1);
            }
        }
        catch (Exception e)
        {
            Debug.LogError(e);
            EditorApplication.Exit(1);
        }
    }
}
