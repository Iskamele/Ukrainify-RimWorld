using System;
using System.Collections.Generic;
using System.Reflection.Emit;
using HarmonyLib;
using Verse;

namespace Ukrainify
{
    /// <summary>
    /// Block Unwanted Minutiae hides messages by comparing them with the game's texts. It does not
    /// know the constructions of our texts (see FilterText), and looks for the Latin T that marks
    /// apparel taken from a corpse, which is «З» in Ukrainian. Without that mod nothing happens here.
    /// </summary>
    public static class BlockUnwantedMinutiaePatch
    {
        const string Tainted = @".*T\)\s*";

        public static void Apply(Harmony harmony)
        {
            var comparer = AccessTools.TypeByName("BlockUnwantedMinutiae.Patches.GenericMessagePatchHelper");
            if (comparer == null) return;
            try
            {
                harmony.Patch(AccessTools.Method(comparer, "CreateComparer"), prefix: new HarmonyMethod(typeof(BlockUnwantedMinutiaePatch), nameof(BeforeCreateComparer)));
                harmony.Patch(AccessTools.Method("BlockUnwantedMinutiae.HarmonyPatches.Messages_Message_4:Prefix"), transpiler: new HarmonyMethod(typeof(BlockUnwantedMinutiaePatch), nameof(OurMarkOfTainted)));
            }
            catch (Exception e)
            {
                // a new version of that mod: its filters work as they did before us
                Log.Warning("[Ukrainify] could not teach Block Unwanted Minutiae our texts: " + e.Message);
            }
        }

        static void BeforeCreateComparer(ref string __0) => __0 = FilterText.Simplify(__0);

        static IEnumerable<CodeInstruction> OurMarkOfTainted(IEnumerable<CodeInstruction> code)
        {
            foreach (var line in code)
            {
                if (line.opcode == OpCodes.Ldstr && (string)line.operand == Tainted) line.operand = @".*[TТЗ]\)\s*";
                yield return line;
            }
        }
    }
}
