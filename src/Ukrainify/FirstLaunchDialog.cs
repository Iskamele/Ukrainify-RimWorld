using System.Linq;
using RimWorld;
using UnityEngine;
using Verse;

namespace Ukrainify
{
    /// <summary>Shown once, over the main menu, when the game runs in Ukrainian.</summary>
    public class FirstLaunchDialog : Window
    {
        public override Vector2 InitialSize => new Vector2(560f, 300f);

        public FirstLaunchDialog()
        {
            doCloseX = false;
            forcePause = true;
            absorbInputAroundWindow = true;
            closeOnClickedOutside = false;
        }

        public override void DoWindowContents(Rect inRect)
        {
            Text.Font = GameFont.Medium;
            Widgets.Label(new Rect(0f, 0f, inRect.width, 40f), "Ukrainify_FirstLaunchTitle".Translate());
            Text.Font = GameFont.Small;
            Widgets.Label(new Rect(0f, 50f, inRect.width, 130f), "Ukrainify_FirstLaunchText".Translate());
            float w = (inRect.width - 20f) / 3f, y = inRect.height - 40f;
            var ids = UkrainifyMod.AvailableSets().Select(s => s.Id).ToList();
            if (Widgets.ButtonText(new Rect(0f, y, w, 40f), "Ukrainify_EnableAll".Translate()))
                Finish(() => UkrainifyMod.Settings.SetAll(ids, true));
            if (Widgets.ButtonText(new Rect(w + 10f, y, w, 40f), "Ukrainify_DisableAll".Translate()))
                Finish(() => UkrainifyMod.Settings.SetAll(ids, false));
            if (Widgets.ButtonText(new Rect(2f * (w + 10f), y, w, 40f), "Ukrainify_Configure".Translate()))
                Finish(() => Find.WindowStack.Add(new Dialog_ModSettings(UkrainifyMod.Instance)));
        }

        void Finish(System.Action then)
        {
            UkrainifyMod.Settings.firstLaunchDone = true;
            then();
            UkrainifyMod.Instance.WriteSettings();
            Close();
        }
    }

    /// <summary>Opens the dialog once, when the main menu first appears.</summary>
    [HarmonyLib.HarmonyPatch(typeof(MainMenuDrawer), nameof(MainMenuDrawer.Init))]
    public static class FirstLaunch
    {
        public static void Postfix()
        {
            var lang = LanguageDatabase.activeLanguage?.folderName ?? "";
            if (UkrainifyMod.Settings.firstLaunchDone || !lang.StartsWith(SetSelector.UkrainianPrefix)
                || !UkrainifyMod.AvailableSets().Any() || Find.WindowStack.IsOpen<FirstLaunchDialog>())
                return;
            Find.WindowStack.Add(new FirstLaunchDialog());
        }
    }
}
