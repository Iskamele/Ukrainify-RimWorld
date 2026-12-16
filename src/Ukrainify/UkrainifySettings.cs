using System.Collections.Generic;
using Verse;

namespace Ukrainify
{
    public class UkrainifySettings : ModSettings
    {
        public bool enabled = true;
        public Dictionary<string, bool> sets = new Dictionary<string, bool>();
        public bool firstLaunchDone;

        public bool IsOn(string id) => !sets.TryGetValue(id, out var on) || on;

        public void SetAll(IEnumerable<string> ids, bool on)
        {
            foreach (var id in ids) sets[id] = on;
        }

        public override void ExposeData()
        {
            Scribe_Values.Look(ref enabled, "enabled", true);
            Scribe_Values.Look(ref firstLaunchDone, "firstLaunchDone", false);
            Scribe_Collections.Look(ref sets, "sets", LookMode.Value, LookMode.Value);
            if (sets == null) sets = new Dictionary<string, bool>();
        }
    }
}
