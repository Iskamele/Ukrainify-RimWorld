#if UKRAINIFY_VERIFY
using System.Linq;
using Verse;

namespace Ukrainify
{
    /// <summary>Apart from Verify, whose static constructor must not run before the defs are ready.</summary>
    public static class VerifyLabel
    {
        /// <summary>a label with an unmistakable accusative, to see where the case table reaches</summary>
        public static void AddTestLabel(SetData data)
        {
            data.Defs.Add(("ThingDef", "Apparel_Duster.label", "тестплащ"));
            data.Case["тестплащ"] = new[] { "тестплащ", "тестплаща", "тестплащу", "ЗНАХІДНИЙ", "тестплащем", "МІСЦЕВИЙ" };
        }
    }

    /// <summary>Development check, compiled only with -p:DefineConstants=UKRAINIFY_VERIFY.</summary>
    [StaticConstructorOnStartup]
    public static class Verify
    {
        static Verify()
        {
            Log.Message($"[Ukrainify] VERIFY generated recipe={DefDatabase<RecipeDef>.GetNamedSilentFail("Make_Apparel_Duster")?.label}");
            var request = default(Verse.Grammar.GrammarRequest);
            request.Rules.Add(new Verse.Grammar.Rule_String("r_root->прямо {lookup: тестплащ; Case; 5}, через символ {lookup: [thing]; Case; 5}"));
            request.Rules.Add(new Verse.Grammar.Rule_String("thing->тестплащ"));
            Log.Message($"[Ukrainify] VERIFY grammar={Verse.Grammar.GrammarResolver.Resolve("r_root", request)}");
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
