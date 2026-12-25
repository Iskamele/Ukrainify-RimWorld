using System.Collections.Generic;
using System.IO;
using System.Linq;
using HarmonyLib;
using UnityEngine;
using Verse;

namespace Ukrainify
{
    public class UkrainifyMod : Mod
    {
        public static UkrainifyMod Instance { get; private set; }
        public static UkrainifySettings Settings => Instance.settings;

        readonly UkrainifySettings settings;
        Vector2 scroll;

        static IReadOnlyList<SetInfo> knownSets;

        /// <summary>every set in this build</summary>
        public static IReadOnlyList<SetInfo> KnownSets => knownSets ??= SetCatalog.Read(Path.Combine(Instance.Content.RootDir, "Sets"));

        public static bool IsMod(string id) => KnownSets.Any(s => s.Id == id && s.IsMod);

        public UkrainifyMod(ModContentPack content) : base(content)
        {
            Instance = this;
            settings = GetSettings<UkrainifySettings>();
            var harmony = new Harmony("iskamele.ukrainify");
            harmony.PatchAll();
            BlockUnwantedMinutiaePatch.Apply(harmony);
        }

        public static string SetDir(string id) => Path.Combine(Instance.Content.RootDir, "Sets", id);

        /// <summary>sets shipped in this build whose package the player has loaded</summary>
        public static IEnumerable<SetInfo> AvailableSets() =>
            KnownSets.Where(s => ModsConfig.IsActive(s.PackageId));

        public static IReadOnlyList<string> SelectedSets(string languageFolder) =>
#if UKRAINIFY_DUMP
            System.Array.Empty<string>();
#else
            SetSelector.Select(AvailableSets(), ModsConfig.IsActive, Settings.enabled, Settings.sets, languageFolder);
#endif

        public override string SettingsCategory() => "Ukrainify_SettingsCategory".Translate();

        public override void DoSettingsWindowContents(Rect inRect)
        {
            var available = AvailableSets().ToList();
            var list = new Listing_Standard();
            list.Begin(inRect);
            list.CheckboxLabeled("Ukrainify_Enabled".Translate(), ref settings.enabled, "Ukrainify_EnabledTip".Translate());
            list.Label("Ukrainify_RestartNote".Translate());
            list.GapLine();
            var buttons = list.GetRect(30f);
            if (Widgets.ButtonText(buttons.LeftHalf().ContractedBy(2f), "Ukrainify_EnableAll".Translate()))
                settings.SetAll(available.Select(s => s.Id), true);
            if (Widgets.ButtonText(buttons.RightHalf().ContractedBy(2f), "Ukrainify_DisableAll".Translate()))
                settings.SetAll(available.Select(s => s.Id), false);
            list.Gap();
            var outRect = list.GetRect(inRect.height - list.CurHeight - 10f);
            var viewRect = new Rect(0f, 0f, outRect.width - 20f, available.Count * 60f);
            Widgets.BeginScrollView(outRect, ref scroll, viewRect);
            var inner = new Listing_Standard();
            inner.Begin(viewRect);
            foreach (var set in available)
            {
                bool on = settings.IsOn(set.Id);
                inner.CheckboxLabeled(set.IsMod ? set.Name : ("Ukrainify_Set_" + set.Id).Translate().ToString(), ref on);
                settings.sets[set.Id] = on;
                if (set.Id == "core")
                    inner.Label("Ukrainify_CoreMixNote".Translate());
            }
            inner.End();
            Widgets.EndScrollView();
            list.End();
        }
    }
}
