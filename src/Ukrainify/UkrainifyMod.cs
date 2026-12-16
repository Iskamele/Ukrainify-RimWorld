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

        /// <summary>Phase 1 sets: Core and the DLC, in the order they appear in the settings.</summary>
        public static readonly SetInfo[] KnownSets =
        {
            new SetInfo("core", "ludeon.rimworld"),
            new SetInfo("royalty", "ludeon.rimworld.royalty"),
            new SetInfo("ideology", "ludeon.rimworld.ideology"),
            new SetInfo("biotech", "ludeon.rimworld.biotech"),
            new SetInfo("anomaly", "ludeon.rimworld.anomaly"),
            new SetInfo("odyssey", "ludeon.rimworld.odyssey"),
        };

        public UkrainifyMod(ModContentPack content) : base(content)
        {
            Instance = this;
            settings = GetSettings<UkrainifySettings>();
            new Harmony("iskamele.ukrainify").PatchAll();
        }

        public static string SetDir(string id) => Path.Combine(Instance.Content.RootDir, "Sets", id);

        /// <summary>sets shipped in this build whose package the player has loaded</summary>
        public static IEnumerable<SetInfo> AvailableSets() =>
            KnownSets.Where(s => Directory.Exists(SetDir(s.Id)) && ModsConfig.IsActive(s.PackageId));

        public static IReadOnlyList<string> SelectedSets(string languageFolder) =>
            SetSelector.Select(AvailableSets(), ModsConfig.IsActive, Settings.enabled, Settings.sets, languageFolder);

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
                inner.CheckboxLabeled(("Ukrainify_Set_" + set.Id).Translate(), ref on);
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
