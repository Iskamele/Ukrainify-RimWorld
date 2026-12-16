#if UKRAINIFY_VERIFY
using System.Linq;
using Verse;

namespace Ukrainify
{
    /// <summary>Development check, compiled only with -p:DefineConstants=UKRAINIFY_VERIFY.</summary>
    [StaticConstructorOnStartup]
    public static class Verify
    {
        static Verify()
        {
            var lang = LanguageDatabase.activeLanguage;
            var beer = DefDatabase<ThingDef>.GetNamedSilentFail("Beer");
            Log.Message($"[Ukrainify] VERIFY language={lang.folderName} sets={string.Join(",", UkrainifyMod.SelectedSets(lang.folderName))}");
            Log.Message($"[Ukrainify] VERIFY keyed={"ClickToJumpToProblem".Translate()}");
            Log.Message($"[Ukrainify] VERIFY label={beer?.label} description={beer?.description}");
            Log.Message($"[Ukrainify] VERIFY lookup={"Випити {lookup: {0}; Case; 3}".Formatted(beer?.label)}");
            Log.Message($"[Ukrainify] VERIFY gender={lang.WordInfo.ResolveGender(beer?.label ?? "")}");
            Log.Message($"[Ukrainify] VERIFY royalty={"RoyalTitleTooltipHasTitle".Translate()}");
        }
    }

    [HarmonyLib.HarmonyPatch(typeof(RimWorld.MainMenuDrawer), nameof(RimWorld.MainMenuDrawer.Init))]
    [HarmonyLib.HarmonyPriority(HarmonyLib.Priority.Last)]
    public static class VerifyMenu
    {
        public static void Postfix() => Log.Message(
            $"[Ukrainify] VERIFY firstLaunchDialog={Find.WindowStack.IsOpen<FirstLaunchDialog>()} done={UkrainifyMod.Settings.firstLaunchDone}");
    }
}
#endif
