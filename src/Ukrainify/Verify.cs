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
            ThingDef Def(string name) => DefDatabase<ThingDef>.GetNamedSilentFail(name);
            foreach (var recipe in new[] { "Make_Apparel_Duster", "Make_Gun_AssaultRifle", "Make_MeleeWeapon_LongSword" })
                Log.Message($"[Ukrainify] VERIFY recipe {recipe}={DefDatabase<RecipeDef>.GetNamedSilentFail(recipe)?.label}");
            foreach (var (thing, stuff) in new[] { ("Stool", "BlocksGranite"), ("Apparel_Jacket", "Leather_Plain"), ("Bed", "WoodLog"), ("MeleeWeapon_LongSword", "Plasteel") })
                Log.Message($"[Ukrainify] VERIFY made of={RimWorld.GenLabel.ThingLabel(Def(thing), Def(stuff))}");
            foreach (var animal in new[] { "Cow", "Megaspider", "Thrumbo" })
                Log.Message($"[Ukrainify] VERIFY {animal}: meat={Def(animal)?.race?.meatDef?.label} corpse={Def(animal)?.race?.corpseDef?.label}");
            var request = default(Verse.Grammar.GrammarRequest);
            request.Rules.Add(new Verse.Grammar.Rule_String("r_root->б’є {lookup: [part]; Case; 4} по {lookup: [target]; Case; 5}"));
            request.Rules.Add(new Verse.Grammar.Rule_String("part->ліва стопа"));
            request.Rules.Add(new Verse.Grammar.Rule_String("target->голова"));
            Log.Message($"[Ukrainify] VERIFY grammar={Verse.Grammar.GrammarResolver.Resolve("r_root", request)}");
            var refuel = DefDatabase<RimWorld.WorkGiverDef>.GetNamedSilentFail("Refuel");
            Log.Message($"[Ukrainify] VERIFY work={"PrioritizeGeneric".Translate(refuel.gerund, "генератор")}");
            Log.Message($"[Ukrainify] VERIFY plurals={string.Join(", ", new[] { "Bison", "Deer", "Husky" }.Select(k => PawnKindDef.Named(k).labelPlural))}");
            Log.Message($"[Ukrainify] VERIFY relation={"почуття до {lookup: {0}; Case; 1} {1}".Formatted("дружина", "Марія")}");
            Log.Message($"[Ukrainify] VERIFY stage={HediffDef.Named("Flu").label}: {string.Join(", ", HediffDef.Named("Flu").stages.Select(x => x.label))}; {RimWorld.BodyDefOf.Human.AllParts.Count} parts, {string.Join(", ", RimWorld.BodyDefOf.Human.AllParts.Skip(20).Take(5).Select(x => x.Label))}");
            Log.Message($"[Ukrainify] VERIFY rules={DefDatabase<RimWorld.InteractionDef>.GetNamedSilentFail("Chitchat").logRulesInitiator.Rules.Count()} e.g. {DefDatabase<RimWorld.InteractionDef>.GetNamedSilentFail("Chitchat").logRulesInitiator.Rules.First()}");
            var rifle = Def("Gun_AssaultRifle");
            foreach (var text in new[] { "Переносить {lookup: TargetA; Case; 3}.", "Переносить TargetA до {lookup: TargetB; Case; 1}." })
                try { Log.Message($"[Ukrainify] VERIFY job={Verse.AI.JobUtility.GetResolvedJobReportRaw(text, rifle.label, rifle, "довгий меч", null, "", null)}"); }
                catch (System.Exception e) { Log.Message($"[Ukrainify] VERIFY job failed: {text} {e.Message}"); }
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
