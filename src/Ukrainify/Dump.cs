#if UKRAINIFY_DUMP
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;
using Verse;

namespace Ukrainify
{
    /// <summary>
    /// Development only (-p:DefineConstants=UKRAINIFY_DUMP): writes every text the loaded mods let a
    /// translator change, as the game itself finds it. Earlier the links between defs are not resolved
    /// yet; no set of ours is applied in this build (UkrainifyMod.SelectedSets), so the texts are English.
    /// One file per mod, SaveData/UkrainifyDump/&lt;packageId&gt;.tsv; tools/extract.py reads them.
    /// </summary>
    [HarmonyPatch(typeof(LoadedLanguage), nameof(LoadedLanguage.InjectIntoData_AfterImpliedDefs))]
    public static class Dump
    {
        static string Esc(string s) => s.Replace("\\", "\\\\").Replace("\r", "").Replace("\n", "\\n").Replace("\t", "\\t");

        [HarmonyPriority(Priority.First)]
        public static void Prefix()
        {
            // an exception here would make the game reset the player's mod list
            try { Write(); }
            catch (Exception e) { Log.Error("[Ukrainify] DUMP done, failed: " + e); }
        }

        static void Write()
        {
            var dir = Path.Combine(GenFilePaths.SaveDataFolderPath, "UkrainifyDump");
            if (Directory.Exists(dir)) Directory.Delete(dir, true);
            Directory.CreateDirectory(dir);
            var rows = new Dictionary<ModContentPack, List<string>>();
            void Add(ModContentPack mod, params string[] cells)
            {
                if (mod == null) return;
                if (!rows.TryGetValue(mod, out var list)) rows[mod] = list = new List<string>();
                list.Add(string.Join("\t", cells.Select(Esc)));
            }
            foreach (var type in GenDefDatabase.AllDefTypesWithDatabases())
            {
                var name = type.Namespace == "Verse" || type.Namespace == "RimWorld" ? type.Name : type.FullName;
                DefInjectionUtility.PossibleDefInjectionTraverser visit = (path, normalizedPath, isCollection, value, values, allowed, fullList, field, def) =>
                {
                    if (!allowed) return;
                    if (isCollection)
                    {
                        if (values == null || !values.Any(v => DefInjectionUtility.ShouldCheckMissingInjection(v, field, def))) return;
                        if (fullList)
                            Add(def.modContentPack, "list", name, path, string.Join("\n", values.Select(v => v.Replace("\n", "\\n"))));
                        else // a list whose length must stay: its lines are translated one by one
                        {
                            int i = 0;
                            foreach (var v in values) Add(def.modContentPack, "text", name, path + "." + i++, v ?? "");
                        }
                    }
                    else if (DefInjectionUtility.ShouldCheckMissingInjection(value, field, def))
                        Add(def.modContentPack, "text", name, path, value);
                };
                foreach (var def in GenDefDatabase.GetAllDefsInDatabaseForDef(type).Where(d => !d.generated).ToList())
                    try { AccessTools.Method(typeof(DefInjectionUtility), "ForEachPossibleDefInjectionInDef").Invoke(null, new object[] { def, visit }); }
                    catch (Exception e) { Log.Message($"[Ukrainify] DUMP skipped the rest of {name} {def.defName} ({def.modContentPack?.PackageId}): {e.InnerException?.Message ?? e.Message}"); }
            }
            var english = LanguageDatabase.defaultLanguage;
            english.LoadData();
            foreach (var pair in english.keyedReplacements)
            {
                var file = (pair.Value.fileSourceFullPath ?? "").Replace('\\', '/');
                var mod = LoadedModManager.RunningModsListForReading.Where(m => file.StartsWith(m.RootDir.Replace('\\', '/') + "/", StringComparison.Ordinal))
                    .OrderByDescending(m => m.RootDir.Length).FirstOrDefault();
                Add(mod, "keyed", Path.GetFileNameWithoutExtension(pair.Value.fileSource), pair.Key, pair.Value.value);
            }
            foreach (var pair in rows)
                File.WriteAllLines(Path.Combine(dir, pair.Key.PackageId.ToLowerInvariant() + ".tsv"), pair.Value);
            Log.Message($"[Ukrainify] DUMP done: {rows.Count} mods, {rows.Values.Sum(r => r.Count)} texts in {dir}");
        }
    }
}
#endif
