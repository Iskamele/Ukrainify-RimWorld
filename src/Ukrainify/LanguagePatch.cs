using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;
using Verse;

namespace Ukrainify
{
    /// <summary>
    /// Writes the enabled sets over the loaded Ukrainian language. Text (Keyed, DefInjected)
    /// goes in right after the game reads the language files; gender and case go in with it, and
    /// again after the game has injected its own data, so nothing it loads later wins. Defs are not
    /// loaded yet when the language files are read, so texts for paths the official translation does
    /// not have are added right before each injection. See docs/prototype.md.
    /// </summary>
    public static class LanguagePatch
    {
        static readonly List<SetData> applied = new List<SetData>();

        [HarmonyPatch(typeof(LoadedLanguage), nameof(LoadedLanguage.LoadData))]
        public static class LoadDataPatch
        {
            public static void Postfix(LoadedLanguage __instance)
            {
                if (!__instance.folderName.StartsWith(SetSelector.UkrainianPrefix, StringComparison.Ordinal)) return;
                try
                {
                    applied.Clear();
                    // the game first: a mod may replace a def of the game, and then its text is the right one
                    foreach (var id in UkrainifyMod.SelectedSets(__instance.folderName))
                    {
                        var data = SetData.Load(UkrainifyMod.SetDir(id));
                        ApplyKeyed(__instance, data);
                        ApplyDefs(__instance, data);
                        foreach (var list in data.Strings) __instance.stringFiles[list.Key] = list.Value;
                        data.IsMod = UkrainifyMod.IsMod(id);
                        applied.Add(data);
                    }
                    // Now, for labels the game generates before the second patch (recipes, meat, corpses).
                    ApplyWordInfo(__instance);
                }
                catch (Exception e)
                {
                    Log.Error("[Ukrainify] could not apply the translation: " + e);
                }
            }
        }

        [HarmonyPatch(typeof(LoadedLanguage), nameof(LoadedLanguage.InjectIntoData_AfterImpliedDefs))]
        public static class WordInfoPatch
        {
            public static void Postfix(LoadedLanguage __instance)
            {
                if (!__instance.folderName.StartsWith(SetSelector.UkrainianPrefix, StringComparison.Ordinal)) return;
                try
                {
                    ApplyWordInfo(__instance);
                }
                catch (Exception e)
                {
                    Log.Error("[Ukrainify] could not apply gender and case: " + e);
                }
            }
        }

        [HarmonyPatch(typeof(LoadedLanguage), nameof(LoadedLanguage.InjectIntoData_BeforeImpliedDefs))]
        public static class NewPathsPatch
        {
            public static void Prefix(LoadedLanguage __instance) => ApplyDefsAgain(__instance);
        }

        [HarmonyPatch(typeof(LoadedLanguage), nameof(LoadedLanguage.InjectIntoData_AfterImpliedDefs))]
        public static class NewPathsOfImpliedDefsPatch
        {
            public static void Prefix(LoadedLanguage __instance) => ApplyDefsAgain(__instance);
        }

        static void ApplyDefsAgain(LoadedLanguage lang)
        {
            if (!lang.folderName.StartsWith(SetSelector.UkrainianPrefix, StringComparison.Ordinal)) return;
            try
            {
                foreach (var data in applied) ApplyDefs(lang, data);
            }
            catch (Exception e)
            {
                Log.Error("[Ukrainify] could not add the texts the official translation lacks: " + e);
            }
        }

        /// <summary>
        /// The game starts a sentence with a capital letter after a colon too, as in English.
        /// In Ukrainian that is a mistake, so the colon is hidden from it while it works.
        /// </summary>
        [HarmonyPatch(typeof(GenText), nameof(GenText.CapitalizeSentences))]
        public static class ColonPatch
        {
            const char Hidden = '\uE03A';

            public static void Prefix(ref string input, out bool __state)
            {
                __state = input != null && input.IndexOf(':') >= 0
                    && LanguageDatabase.activeLanguage?.folderName.StartsWith(SetSelector.UkrainianPrefix, StringComparison.Ordinal) == true;
                if (__state) input = input.Replace(':', Hidden);
            }

            public static void Postfix(ref string __result, bool __state)
            {
                if (__state) __result = __result?.Replace(Hidden, ':');
            }
        }

        /// <summary>The game has no plural rules for Ukrainian: {X_plural} and counted labels came out in the singular.</summary>
        [HarmonyPatch(typeof(LanguageWorker), nameof(LanguageWorker.Pluralize), typeof(string), typeof(Gender), typeof(int))]
        public static class PluralPatch
        {
            public static bool Prefix(string str, int count, ref string __result)
            {
                if (string.IsNullOrEmpty(str)
                    || LanguageDatabase.activeLanguage?.folderName.StartsWith(SetSelector.UkrainianPrefix, StringComparison.Ordinal) != true)
                    return true;
                foreach (var data in applied)
                    if (data.Pluralize(str, count) is string plural)
                    {
                        __result = plural;
                        return false;
                    }
                return true;
            }
        }

        [HarmonyPatch]
        public static class CapitalMarkPatch
        {
            public static IEnumerable<System.Reflection.MethodBase> TargetMethods() =>
                AccessTools.GetDeclaredMethods(typeof(Verse.Grammar.GrammarResolver))
                    .Where(m => (m.Name == "Resolve" || m.Name == "ResolveUnsafe") && m.ReturnType == typeof(string));

            public static void Postfix(ref string __result) => __result = CapitalMark.Apply(__result);
        }

        [HarmonyPatch(typeof(RimWorld.IdeoFoundation_Deity), nameof(RimWorld.IdeoFoundation_Deity.GenerateTextSymbols))]
        public static class BelieverPatch
        {
            public static void Postfix(RimWorld.IdeoFoundation_Deity __instance)
            {
                if (LanguageDatabase.activeLanguage?.folderName.StartsWith(SetSelector.UkrainianPrefix, StringComparison.Ordinal) != true) return;
                var deities = __instance.DeitiesListForReading.Select(d => d.name).ToList();
                __instance.ideo.memberName = Believer.Lower(__instance.ideo.memberName, deities);
                __instance.ideo.adjective = Believer.Lower(__instance.ideo.adjective, deities);
            }
        }

        [HarmonyPatch(typeof(Verse.AI.JobUtility), nameof(Verse.AI.JobUtility.GetResolvedJobReportRaw))]
        public static class JobReportPatch
        {
            public static void Prefix(ref string baseText, string aText, string bText, string cText) =>
                baseText = JobReport.Expand(baseText, aText, bText, cText);
        }

        static void ApplyKeyed(LoadedLanguage lang, SetData data)
        {
            foreach (var pair in data.Keyed)
            {
                if (lang.keyedReplacements.TryGetValue(pair.Key, out var existing))
                {
                    existing.value = pair.Value;
                    existing.isPlaceholder = false;
                }
                else
                {
                    lang.keyedReplacements[pair.Key] = new LoadedLanguage.KeyedReplacement
                    {
                        key = pair.Key, value = pair.Value, fileSource = "Ukrainify", fileSourceFullPath = "Ukrainify"
                    };
                }
            }
        }

        static void ApplyDefs(LoadedLanguage lang, SetData data)
        {
            foreach (var (type, path, text) in data.Defs)
            {
                var injection = Injection(lang, type, path);
                if (injection == null) continue;
                injection.injection = text;
                injection.fullListInjection = null;
                injection.isPlaceholder = false;
            }
            foreach (var (type, path, items) in data.Lists)
            {
                var injection = Injection(lang, type, path);
                if (injection == null) continue;
                injection.injection = null;
                injection.fullListInjection = items;
                injection.isPlaceholder = false;
            }
        }

        /// <summary>the game's injection at this path, or a new one when the def exists; null otherwise</summary>
        static DefInjectionPackage.DefInjection Injection(LoadedLanguage lang, string typeName, string path)
        {
            var defType = GenTypes.GetTypeInAnyAssembly(typeName, "Verse") ?? GenTypes.GetTypeInAnyAssembly(typeName, "RimWorld");
            if (defType == null) return null;
            var package = lang.defInjections.FirstOrDefault(p => p.defType == defType);
            if (package == null)
            {
                package = new DefInjectionPackage(defType);
                lang.defInjections.Add(package);
            }
            if (package.injections.TryGetValue(path, out var existing)) return existing;
            var defName = path.Split('.')[0];
            if (GenDefDatabase.GetDefSilentFail(defType, defName, false) == null) return null;
            var created = new DefInjectionPackage.DefInjection { path = path };
            package.injections[path] = created;
            return created;
        }

        /// <summary>mods first: where a word of theirs is a word of the game too, the game's forms win</summary>
        static void ApplyWordInfo(LoadedLanguage lang)
        {
            foreach (var data in applied.OrderByDescending(d => d.IsMod)) ApplyWordInfo(lang, data);
        }

        static void ApplyWordInfo(LoadedLanguage lang, SetData data)
        {
            var wordInfo = lang.WordInfo;
            var genders = Traverse.Create(wordInfo).Field("genders").GetValue<Dictionary<string, Gender>>();
            if (genders != null)
                foreach (var pair in data.Genders)
                    genders[pair.Key] = pair.Value == "Male" ? Gender.Male : pair.Value == "Female" ? Gender.Female : Gender.None;
            var cases = wordInfo.GetLookupTable("Case");
            foreach (var pair in data.Case)
                cases[pair.Key] = pair.Value;
        }
    }
}
