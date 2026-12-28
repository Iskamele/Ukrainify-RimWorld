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
            var tables = HarmonyLib.Traverse.Create(lang.WordInfo).Field("lookupTables").GetValue() as System.Collections.IDictionary;
            Log.Message($"[Ukrainify] VERIFY plural worker={lang.Worker.GetType().Name} tables={string.Join(",", tables?.Keys.Cast<object>() ?? new object[0])}: " + string.Join("; ", new[] { "граната", "заряд", "стрибок", "щит" }
                .Select(w => $"{w} → {lang.Worker.Pluralize(w, Gender.None, -1)}, 1 {lang.Worker.Pluralize(w, Gender.None, 1)}, 3 {lang.Worker.Pluralize(w, Gender.None, 3)}, 7 {lang.Worker.Pluralize(w, Gender.None, 7)}")));
            var beer = DefDatabase<ThingDef>.GetNamedSilentFail("Beer");
            Log.Message($"[Ukrainify] VERIFY language={lang.folderName} sets={string.Join(",", UkrainifyMod.SelectedSets(lang.folderName))}");
            Log.Message($"[Ukrainify] VERIFY keyed={"ClickToJumpToProblem".Translate()}");
            Log.Message($"[Ukrainify] VERIFY label={beer?.label} description={beer?.description}");
            Log.Message($"[Ukrainify] VERIFY lookup={"Випити {lookup: {0}; Case; 3}".Formatted(beer?.label)}");
            Log.Message($"[Ukrainify] VERIFY gender={lang.WordInfo.ResolveGender(beer?.label ?? "")}");
            Backstories();
            Generated();
            PlainFormats();
            Log.Message($"[Ukrainify] VERIFY royalty={"RoyalTitleTooltipHasTitle".Translate()}");
        }

        /// <summary>
        /// Texts the game puts through string.Format, which throws on {lookup: ...}: the letter of a raid,
        /// made by the game for every way to arrive (a raid whose letter throws starts again on every tick),
        /// and the lines of the same kind in the defs of all mods.
        /// </summary>
        private static void PlainFormats()
        {
            int letters = 0, lines = 0;
            var bad = new System.Collections.Generic.List<string>();
            var parms = new RimWorld.IncidentParms
            {
                faction = new RimWorld.Faction { def = RimWorld.FactionDefOf.Pirate, Name = "Ікла" },
                raidStrategy = RimWorld.RaidStrategyDefOf.ImmediateAttack,
            };
            foreach (var (worker, friendly) in new (RimWorld.IncidentWorker, bool)[] { (new RimWorld.IncidentWorker_RaidEnemy(), false), (new RimWorld.IncidentWorker_RaidFriendly(), true) })
            {
                var letter = HarmonyLib.AccessTools.Method(worker.GetType(), "GetLetterText");
                foreach (var mode in DefDatabase<RimWorld.PawnsArrivalModeDef>.AllDefsListForReading)
                {
                    if ((friendly ? mode.textFriendly : mode.textEnemy) == null) continue;
                    parms.raidArrivalMode = mode;
                    letters++;
                    try
                    {
                        var text = (string)letter.Invoke(worker, new object[] { parms, new System.Collections.Generic.List<Pawn>() });
                        if (mode.defName == "EdgeWalkIn") Log.Message($"[Ukrainify] VERIFY raid letter: {text.Replace("\n", "⏎")}");
                    }
                    catch (System.Exception e) { bad.Add($"{mode.defName} friendly={friendly}: {(e.InnerException ?? e).GetType().Name} {(e.InnerException ?? e).Message}"); }
                }
            }
            void Line(Def def, string text)
            {
                if (text.NullOrEmpty()) return;
                lines++;
                try { string.Format(text, "а", "б"); }
                catch (System.FormatException) { bad.Add($"{def.defName}: {text}"); }
            }
            foreach (var def in DefDatabase<MentalStateDef>.AllDefsListForReading) Line(def, def.baseInspectLine);
            foreach (var def in DefDatabase<ThingDef>.AllDefsListForReading) Line(def, def.ingestible?.ingestCommandString);
            foreach (var def in DefDatabase<RimWorld.StatDef>.AllDefsListForReading) Line(def, def.formatString);
            Log.Message($"[Ukrainify] VERIFY plain formats: {letters} raid letters, {lines} lines, BAD {bad.Count}: {string.Join(" / ", bad.Take(10))}");
        }

        /// <summary>Sentences the game itself generates from our rule lists; art and books need a tale or a book.</summary>
        private static void Generated()
        {
            void Say(string root, int count, params string[] packs)
            {
                int bad = 0;
                for (int n = 0; n < count; n++)
                {
                    var request = default(Verse.Grammar.GrammarRequest);
                    foreach (var name in packs) request.Includes.Add(DefDatabase<RulePackDef>.GetNamed(name));
                    void Set(string key, string value) => request.Rules.Add(new Verse.Grammar.Rule_String(key, value));
                    foreach (var (who, name, he) in new[] { ("INITIATOR", "Тарас", true), ("RECIPIENT", "Марія", false), ("ORIGINALTARGET", "Остап", true), ("SUBJECT", "Марія", false), ("ANYPAWN", n % 2 == 0 ? "Тарас" : "Марія", n % 2 == 0), ("PAWN", n % 2 == 0 ? "Тарас" : "Марія", n % 2 == 0) })
                    {
                        Set(who + "_definite", name); Set(who + "_nameDef", name); Set(who + "_nameFull", name); Set(who + "_nameIndef", name); Set(who + "_label", name);
                        Set(who + "_gender", he ? "Male" : "Female"); request.Constants[who + "_gender"] = he ? "Male" : "Female";
                        Set(who + "_possessive", he ? "його" : "її"); Set(who + "_objective", he ? "його" : "її"); Set(who + "_pronoun", he ? "він" : "вона");
                        request.Constants[who + "_flesh"] = "Normal";
                    }
                    foreach (var (key, value) in new[] { ("WEAPON_label", "довгий меч"), ("TOOL_label", "лезо"), ("WEAPON_projectile_label", "куля"), ("recipient_part0_label", "ліва рука"), ("recipient_part_destroyed0_label", "ніс"), ("recipient_part_damaged0_label", "ліва рука"), ("CULPRITHEDIFF_labelNoun", "рана"), ("CULPRITHEDIFF_labelNounPretty", "рана"), ("date", "5503"), ("date_season", "осінь 5503"), ("subject_primary", "кулінарія"), ("subject_secondary", "гірництво"), ("subject_primary_story", "готує пемікан"), ("subject_primary_gerund", "приготування пемікану"), ("subject_secondary_gerund", "видобуток каменю"), ("subject_tertiary_gerund", "різьба по дереву"), ("subject", "кулінарія"), ("ANYPAWN_kind", "торговець"), ("ANYPAWN_factionName", "Вільна спілка"), ("weapon_type", "кулемет"), ("trait_adjective", "вогняний"), ("questMapFeature", "стародавній склад"), ("questMapText", "це тут") }) Set(key, value);
                    foreach (var (key, value) in new[] { ("recipient_part_count", "1"), ("recipient_part_destroyed_count", (n % 2).ToString()), ("recipient_part_damaged_count", "1"), ("INITIATOR_skill", (n * 3 % 20).ToString()), ("IMPLEMENTOWNER_type", "weapon"), ("deflected", packs[0].Contains("Deflect") ? "True" : "False"), ("ORIGINALTARGET_mobile", "True"), ("quality", (n % 7).ToString()), ("has_subject_secondary", "true"), ("length_subject_primary", "9"), ("length_subject_secondary", "9") })
                        request.Constants[key] = value;
                    var text = Verse.Grammar.GrammarResolver.Resolve(root, request, null, false);
                    if (text.IndexOfAny(new[] { '[', ']', '{', '}' }) >= 0 || text.Contains("ERR")) bad++;
                    if (n < 3) Log.Message($"[Ukrainify] VERIFY generated {packs[0]}: {text}");
                }
                if (bad > 0) Log.Message($"[Ukrainify] VERIFY generated BAD {packs[0]}: {bad} of {count}");
            }
            foreach (var pack in DefDatabase<RulePackDef>.AllDefsListForReading.Where(d => d.defName.StartsWith("Maneuver_") && d.defName.Contains("_Melee")).ToList())
                Say("r_logentry", 40, pack.defName);
            foreach (var way in new[] { "Combat_RangedDamage", "Combat_RangedDeflect", "Combat_ExplosionImpact" }) Say("r_logentry", 40, way, "Damage_Bomb");
            foreach (var one in new[] { "Combat_RangedFire", "Combat_RangedFire_Thrown", "Combat_RangedMiss", "Transition_Died", "Transition_Downed", "Event_Stun", "DamageEvent_Ceiling" }) Say("r_logentry", 40, one);
            Say("r_art_description", 40, "ArtDescription_Sculpture", "ArtDescriptionRoot_Taleless", "ArtDescriptionUtility_Global", "GlobalUtility", "TalelessImages");
            foreach (var name in new[] { "NamerOcean", "NamerWorld", "NamerSettlementOutlander", "NamerSettlementTribal", "NamerFactionPirate", "NamerFactionTribal", "NamerFactionOutlander", "NamerTraderGeneral", "NamerArtSculpture", "NamerScenario", "NamerAnimalGenericFemale" })
                Log.Message($"[Ukrainify] VERIFY generated names {name}: " + string.Join("; ", Enumerable.Range(0, 8).Select(_ => RimWorld.NameGenerator.GenerateName(DefDatabase<RulePackDef>.GetNamed(name)))));
            foreach (var book in new[] { "Novel", "TextBook", "Schematic" }) Say("title", 40, "Namer_" + book);
            foreach (var book in new[] { "Novel", "SkillBook", "Schematic" }) Say("desc", 40, "Description_" + book);
            foreach (var file in new[] { "Words/Nouns/Animals", "Words/Verbs/Friendly", "Names/Animal_Unisex", "WordParts/Syllables_English", "Names/Mech_Unisex", "Names/Creepjoiner_Nick" })
                Log.Message($"[Ukrainify] VERIFY generated list {file}: " + (Translator.TryGetTranslatedStringsForFile(file, out var words) ? $"{words.Count}: {string.Join(", ", words.Take(6))}" : "none"));
            if (ModsConfig.BiotechActive)
            {
                var genes = DefDatabase<GeneDef>.AllDefsListForReading;
                // GeneUtility.GenerateXenotypeNameFromGenes needs a running game (it looks for pawns), so its steps are repeated here
                string Xenotype()
                {
                    var request = default(Verse.Grammar.GrammarRequest);
                    request.Includes.Add(DefDatabase<RulePackDef>.GetNamed("NamerXenotype"));
                    foreach (var pack in genes.Where(g => g.symbolPack != null).InRandomOrder().Take(6).Select(g => g.symbolPack))
                    {
                        foreach (var x in pack.prefixSymbols ?? new System.Collections.Generic.List<GeneSymbolPack.WeightedSymbol>()) request.Rules.Add(new Verse.Grammar.Rule_String("genePrefix", x.symbol));
                        foreach (var x in pack.suffixSymbols ?? new System.Collections.Generic.List<GeneSymbolPack.WeightedSymbol>()) request.Rules.Add(new Verse.Grammar.Rule_String("geneSuffix", x.symbol));
                        foreach (var x in pack.wholeNameSymbols ?? new System.Collections.Generic.List<GeneSymbolPack.WeightedSymbol>()) request.Rules.Add(new Verse.Grammar.Rule_String("wholeName", x.symbol));
                    }
                    return Verse.Grammar.GrammarResolver.Resolve("r_name", request, null, false);
                }
                Log.Message("[Ukrainify] VERIFY biotech xenotype names: " + string.Join("; ", Enumerable.Range(0, 60).Select(_ => Xenotype())));
                Log.Message("[Ukrainify] VERIFY biotech genes: " + string.Join("; ", genes.InRandomOrder().Take(40).Select(g => $"{g.label} ({g.LabelShortAdj})")));
                foreach (var tier in new[] { "0", "1", "2", "3", "4" })
                    foreach (var girl in new[] { false, true })
                    {
                        int bad = 0;
                        for (int n = 0; n < 100; n++)
                        {
                            var request = default(Verse.Grammar.GrammarRequest);
                            request.Includes.Add(DefDatabase<RulePackDef>.GetNamed("GrowthMomentFlavor"));
                            request.Constants["tierSection"] = tier;
                            foreach (var rule in Verse.Grammar.GrammarUtility.RulesForPawn("PAWN", new NameSingle(girl ? "Марія" : "Тарас"), "", RimWorld.PawnKindDefOf.Colonist, girl ? Gender.Female : Gender.Male, null, 7, 7, "", false, false, false, null, false, "", request.Constants, false))
                                request.Rules.Add(rule);
                            var text = Verse.Grammar.GrammarResolver.Resolve("r_root", request, null, false);
                            if (text.IndexOfAny(new[] { '[', ']', '{', '}' }) >= 0 || text.Contains("ERR")) bad++;
                            if (n == 0) Log.Message($"[Ukrainify] VERIFY biotech growth {tier}: {text}");
                        }
                        if (bad > 0) Log.Message($"[Ukrainify] VERIFY biotech growth BAD {tier}: {bad} of 100");
                    }
                foreach (var pack in DefDatabase<RulePackDef>.AllDefsListForReading.Where(d => d.modContentPack?.PackageId == "ludeon.rimworld.biotech" && d.defName.StartsWith("Namer") && d.RulesPlusIncludes.Any(r => r.keyword == "r_name") && d.defName != "NamerXenotype" && d.defName != "NamerGenepack").ToList())
                    Log.Message($"[Ukrainify] VERIFY biotech names {pack.defName}: " + string.Join("; ", Enumerable.Range(0, 8).Select(_ => RimWorld.NameGenerator.GenerateName(pack, Enumerable.Empty<string>(), false, "r_name"))));
            }
            if (ModsConfig.OdysseyActive)
            {
                Say("r_statue_description", 200, "ArtDescription_Statue");
                Say("r_statue_name", 200, "NamerStatue");
                Say("r_weapon_name", 200, "NamerUniqueWeapon");
                Say("title", 200, "Namer_Map");
                Say("desc", 200, "Description_Map");
                foreach (var pack in DefDatabase<RulePackDef>.AllDefsListForReading.Where(d => d.modContentPack?.PackageId == "ludeon.rimworld.odyssey" && d.defName.StartsWith("Namer") && d.RulesPlusIncludes.Any(r => r.keyword == "r_name")).ToList())
                    Log.Message($"[Ukrainify] VERIFY odyssey names {pack.defName}: " + string.Join("; ", Enumerable.Range(0, 5).Select(_ => RimWorld.NameGenerator.GenerateName(pack, Enumerable.Empty<string>(), false, "r_name"))));
            }
            if (ModsConfig.AnomalyActive)
            {
                Log.Message($"[Ukrainify] VERIFY ritual={"ритуал {lookup: {RITUAL_definite}; Case; 1}".Formatted(DefDatabase<RimWorld.PsychicRitualDef>.AllDefsListForReading.First(d => d.defName == "Brainwipe").Named("RITUAL"))}");
                Say("title", 200, "Namer_Tome");
                Say("desc", 200, "Description_Tome");
                Say("r_root", 200, "LabyrinthRamblings");
                Say("r_root", 40, "NamerBiosignature");
                Say("r_art_description", 200, "ArtDescription_CubeSculpture");
                Say("r_art_description", 200, "ArtDescription_VoidSculpture");
                Say("r_art_name", 40, "NamerArtCubeSculpture");
                Say("r_art_name", 40, "NamerArtVoidSculpture");
                foreach (var one in DefDatabase<RulePackDef>.AllDefsListForReading.Where(d => d.modContentPack?.PackageId == "ludeon.rimworld.anomaly" && d.defName.StartsWith("Event_")).ToList())
                    Say("r_logentry", 20, one.defName);
            }
            if (ModsConfig.IdeologyActive) Religions(300);
            foreach (var set in UkrainifyMod.AvailableSets().Where(s => s.IsMod)) ModTexts(set);
            foreach (var dlc in new[] { "royalty", "biotech", "odyssey", "anomaly", "ideology" })
            {
                var latin = GenDefDatabase.AllDefTypesWithDatabases().SelectMany(t => GenDefDatabase.GetAllDefsInDatabaseForDef(t))
                    .Where(d => d.modContentPack?.PackageId == "ludeon.rimworld." + dlc && !d.label.NullOrEmpty() && !d.label.Any(c => c >= 'А' && c <= 'ґ')).Select(d => $"{d.GetType().Name} {d.defName}={d.label}").ToList();
                Log.Message("[Ukrainify] VERIFY key categories: " + string.Join("; ", DefDatabase<KeyBindingCategoryDef>.AllDefsListForReading.Where(d => d.defName.StartsWith("Architect_")).Take(4).Select(d => $"{d.label}: {d.description}")));
                Log.Message($"[Ukrainify] VERIFY {dlc} labels without Cyrillic: {latin.Count}: {string.Join(", ", latin.Take(30))}");
            }
            var quests = DefDatabase<RimWorld.QuestScriptDef>.AllDefsListForReading;
            var lines = quests.SelectMany(q => new[] { q.questNameRules, q.questDescriptionRules, q.questDescriptionAndNameRules, q.questContentRules, q.questSubjectRules }
                .Where(p => p != null).SelectMany(p => p.Rules).Select(r => (q.defName, text: r.ToString()))).ToList();
            var trade = lines.FirstOrDefault(l => l.defName == "TradeRequest" && l.text.Contains("requestedThingCount"));
            Log.Message($"[Ukrainify] VERIFY quests={quests.Count} rules={lines.Count}, of several lines {lines.Count(l => l.text.Contains("\n"))}; TradeRequest: {trade.text?.Replace("\n", "⏎")}");
            Log.Message($"[Ukrainify] VERIFY quests, five pigs={"Прихистити 5 {lookup: {0}; Case; 1}".Formatted("свині")}");
            foreach (var topic in new[] { "приручення тварин", "те, як приручається вовк", "вовк: друг чи ворог" })
                Log.Message($"[Ukrainify] VERIFY topic={"говорять про {lookup: {0}; Case; 3}".Formatted(topic)}");
        }

        /// <summary>
        /// Block Unwanted Minutiae: each of its filters, made of our text, must catch that text with words
        /// in place of the placeholders; three real messages go through the game (caught, caught, shown).
        /// </summary>
        internal static void Filters()
        {
            var helper = HarmonyLib.AccessTools.TypeByName("BlockUnwantedMinutiae.Patches.GenericMessagePatchHelper");
            if (helper == null) return;
            var type = HarmonyLib.AccessTools.TypeByName("BlockUnwantedMinutiae.BUMSettings");
            foreach (var kind in new[] { "GenericMessageLabels", "GenericLetterLabels" })
            {
                var labels = (System.Collections.Generic.IReadOnlyList<string>)HarmonyLib.AccessTools.Property(type, kind).GetValue(null);
                var missed = new System.Collections.Generic.List<string>();
                foreach (var label in labels)
                {
                    string raw = label.Translate();
                    var shown = System.Text.RegularExpressions.Regex.Replace(raw, @"\{lookup: \{[^{}]*\}; Case; \d+\}|\{[^{}]*\}", "слово");
                    var comparer = (System.Text.RegularExpressions.Regex)HarmonyLib.AccessTools.Method(helper, "CreateComparer").Invoke(null, new object[] { raw });
                    if (!comparer.IsMatch(shown)) missed.Add($"{label}: {raw}");
                }
                Log.Message($"[Ukrainify] VERIFY filters {kind}: {labels.Count}, missed {missed.Count}: {string.Join(" / ", missed.Take(10))}");
            }
            var settings = HarmonyLib.Traverse.Create(HarmonyLib.AccessTools.Field("BlockUnwantedMinutiae.BUMMod:Instance").GetValue(null)).Field("Settings");
            var active = settings.Field("activeMessagePatches");
            var tainted = settings.Field("TaintedMessagePatch");
            var (oldActive, oldTainted) = (active.GetValue(), tainted.GetValue());
            var reset = HarmonyLib.AccessTools.Method(helper, "ResetPatches");
            active.SetValue(new System.Collections.Generic.List<string> { "MessageConditionCauserDespawned" });
            tainted.SetValue(true);
            reset.Invoke(null, null);
            foreach (var text in new string[] { "MessageConditionCauserDespawned".Translate("генератор"), "MessageDeterioratedAway".Translate("штани (погана 50% З)"), "MessageDeterioratedAway".Translate("штани (погана 50%)") })
            {
                Messages.Message(text, LookTargets.Invalid, RimWorld.MessageTypeDefOf.SilentInput, false);
                var live = HarmonyLib.Traverse.Create(typeof(Messages)).Field("liveMessages").GetValue<System.Collections.Generic.List<Message>>();
                Log.Message($"[Ukrainify] VERIFY filter live «{text}» shown={live.Any(m => string.Equals(m.text, text, System.StringComparison.OrdinalIgnoreCase))}");
            }
            Messages.Clear();
            active.SetValue(oldActive);
            tainted.SetValue(oldTainted);
            reset.Invoke(null, null);
        }

        /// <summary>
        /// Every text of a mod's set must be in the game: Keyed as it is, a def's text at its path; and
        /// what the mod still shows in English (new texts, texts made in its code) is counted.
        /// </summary>
        private static void ModTexts(SetInfo set)
        {
            var data = SetData.Load(UkrainifyMod.SetDir(set.Id));
            var lang = LanguageDatabase.activeLanguage;
            var lost = data.Keyed.Where(k => !lang.keyedReplacements.TryGetValue(k.Key, out var r) || r.value != k.Value).Select(k => k.Key).ToList();
            var injected = lang.defInjections.SelectMany(p => p.injections.Values).ToLookup(i => i.path);
            foreach (var (type, path, text) in data.Defs)
                if (!injected[path].Any(i => i.injected && i.injection == text)) lost.Add(type + "|" + path);
            foreach (var (type, path, items) in data.Lists)
                if (!injected[path].Any(i => i.injected && i.fullListInjection != null)) lost.Add(type + "|" + path);
            var english = GenDefDatabase.AllDefTypesWithDatabases().SelectMany(t => GenDefDatabase.GetAllDefsInDatabaseForDef(t))
                .Where(d => d.modContentPack?.PackageId == set.PackageId && !d.generated && !d.label.NullOrEmpty() && !d.label.Any(c => c >= 'А' && c <= 'ґ'))
                .Select(d => $"{d.GetType().Name} {d.defName}={d.label}").ToList();
            // what the game could translate and still shows in English; a rule without an arrow is a torn paragraph
            var latin = new System.Collections.Generic.List<string>();
            var torn = new System.Collections.Generic.List<string>();
            foreach (var type in GenDefDatabase.AllDefTypesWithDatabases())
            {
                DefInjectionUtility.PossibleDefInjectionTraverser visit = (path, normalized, isCollection, value, values, allowed, fullList, field, def) =>
                {
                    if (!allowed) return;
                    foreach (var text in isCollection ? values ?? new string[0] : new[] { value })
                    {
                        if (field.Name == "rulesStrings" && text != null && !text.Contains("->")) torn.Add(path);
                        if (text == null || !DefInjectionUtility.ShouldCheckMissingInjection(text, field, def)) continue;
                        // the books of a research project without texts of its own: another mod puts them there
                        if (def is ResearchProjectDef && path.Contains(".generalRules.")) continue;
                        var words = field.Name == "rulesStrings" ? System.Text.RegularExpressions.Regex.Replace(text.Substring(text.IndexOf("->") + 2), @"\[[^\]]*\]", "") : text;
                        if (words.Any(c => c >= 'a' && c <= 'z') && !text.Any(c => c >= 'А' && c <= 'ґ')) latin.Add($"{path}={text}");
                    }
                };
                foreach (var def in GenDefDatabase.GetAllDefsInDatabaseForDef(type).Where(d => !d.generated && d.modContentPack?.PackageId == set.PackageId).ToList())
                    try { HarmonyLib.AccessTools.Method(typeof(DefInjectionUtility), "ForEachPossibleDefInjectionInDef").Invoke(null, new object[] { def, visit }); }
                    catch (System.Exception e) { Log.Message($"[Ukrainify] VERIFY skipped the rest of {def.defName}: {e.InnerException?.Message}"); }
            }
            Log.Message($"[Ukrainify] VERIFY still English {set.Id}: {latin.Count}: {string.Join(" / ", latin.Select(l => l.Substring(l.IndexOf('=') + 1)).Distinct().Take(80))}; torn rules {torn.Count}: {string.Join(", ", torn.Distinct().Take(6))}");
            Log.Message($"[Ukrainify] VERIFY mod {set.Id}: {data.Keyed.Count + data.Defs.Count + data.Lists.Count} texts, not in the game {lost.Count}: {string.Join(", ", lost.Take(15))}; labels without Cyrillic {english.Count}: {string.Join(", ", english.Take(15))}");
        }

        /// <summary>
        /// Whole religions made by the game's own generator. It numbers them through the current game,
        /// so an empty one with an empty world is put in place for the time of the check.
        /// </summary>
        private static void Religions(int count)
        {
            var before = Current.Game;
            int bad = 0, failed = 0;
            try
            {
                Current.Game = new Game { World = new RimWorld.Planet.World { factionManager = new RimWorld.FactionManager(), ideoManager = new RimWorld.IdeoManager(), worldPawns = new RimWorld.Planet.WorldPawns(), worldObjects = new RimWorld.Planet.WorldObjectsHolder() } };
                // each faction likes other memes; those that the game refuses are left out
                var factions = DefDatabase<RimWorld.FactionDef>.AllDefsListForReading.Where(f => f.humanlikeFaction && !f.hidden && !f.isPlayer).ToList();
                var memes = new System.Collections.Generic.HashSet<string>();
                for (int n = 0; n < count; n++)
                {
                    try
                    {
                        var ideo = RimWorld.IdeoGenerator.GenerateIdeo(new RimWorld.IdeoGenerationParms(factions[n % factions.Count]));
                        memes.UnionWith(ideo.memes.Select(x => x.defName));
                        var names = $"{ideo.name} | {ideo.adjective} | {ideo.memberName}, {ideo.MemberNamePlural} | {ideo.leaderTitleMale} | " +
                            string.Join("; ", ideo.PreceptsListForReading.Where(x => x is RimWorld.Precept_Ritual || x is RimWorld.Precept_Role || x is RimWorld.Precept_Building).Select(x => x.Label).Distinct());
                        var text = ideo.description + names;
                        // people in the stories and weapons with a persona keep their Latin names
                        bool latin = names.StripTags().Any(c => c >= 'a' && c <= 'z');
                        if (latin || text.IndexOfAny(new[] { '[', ']', '{', '}', '↑' }) >= 0 || text.Contains("ERR") || text.Contains("uk_")) { bad++; if (bad <= 10) Log.Message($"[Ukrainify] VERIFY religion BAD {string.Join("+", ideo.memes.Select(x => x.defName))}: {names} || {ideo.description}"); }
                        if (n < 25) { Log.Message($"[Ukrainify] VERIFY religion names: {names}"); Log.Message($"[Ukrainify] VERIFY religion story: {string.Join("+", ideo.memes.Select(x => x.defName))}: {ideo.description.Replace("\n", " ")}"); }
                    }
                    catch (System.Exception e) { failed++; if (failed <= 2) Log.Message($"[Ukrainify] VERIFY religion failed: {e}"); }
                }
                Log.Message($"[Ukrainify] VERIFY religions of {factions.Count} factions, {memes.Count} of {DefDatabase<RimWorld.MemeDef>.DefCount} memes seen: {string.Join(", ", memes)}");
            }
            finally { Current.Game = before; }
            Log.Message($"[Ukrainify] VERIFY religions: {count}, BAD {bad}, failed {failed}");
        }

        /// <summary>
        /// Every backstory as the game shows it to a man and to a woman. The name is put in by hand:
        /// Pawn.AdjustedFor needs a complete pawn, and there is none without a running game.
        /// </summary>
        private static void Backstories()
        {
            var all = DefDatabase<RimWorld.BackstoryDef>.AllDefsListForReading;
            Log.Message($"[Ukrainify] VERIFY backstories={all.Count}, without a female title: {all.Count(b => b.titleFemale.NullOrEmpty())}, without a short one: {all.Count(b => b.titleShortFemale.NullOrEmpty())}");
            // Royalty and Anomaly have some until they are translated.
            Log.Message($"[Ukrainify] VERIFY backstories still without: {string.Join(", ", all.Where(b => b.titleFemale.NullOrEmpty()).Select(b => b.defName + "/" + b.modContentPack?.PackageId))}");
            foreach (var (gender, name) in new[] { (Gender.Male, "Тарас"), (Gender.Female, "Марія") })
            {
                var pawn = new Pawn { def = RimWorld.ThingDefOf.Human, kindDef = RimWorld.PawnKindDefOf.Colonist, gender = gender, Name = new NameSingle(name) };
                int shown = 0, bad = 0, core = 0, capitals = 0;
                foreach (var story in all)
                {
                    string text;
                    try { text = story.description.Formatted(pawn.Named("PAWN")).Resolve().Replace("[PAWN_nameDef]", name).Replace("[PAWN_nameFull]", name); }
                    catch (System.Exception e) { text = "{" + e.ToString().Replace("\n", " ").Substring(0, 220); }
                    if (story.modContentPack?.PackageId != "ludeon.rimworld") continue;
                    core++;
                    if (System.Text.RegularExpressions.Regex.IsMatch(text, ": [А-ЯІЇЄҐ]") && capitals++ < 5)
                        Log.Message($"[Ukrainify] VERIFY backstory capital after a colon {story.defName}: {text.Replace("\n", " ")}");
                    if (text.IndexOfAny(new[] { '{', '}', '[', ']' }) >= 0 && bad++ < 5)
                        Log.Message($"[Ukrainify] VERIFY backstory unresolved {story.defName}: {text}");
                    if (story.defName is "Blacksmith7" or "AIProgrammer22" && shown++ < 2)
                        Log.Message($"[Ukrainify] VERIFY backstory {gender}: {story.TitleFor(gender)} ({story.TitleShortFor(gender)}): {text.Replace("\n", " ")}");
                }
                Log.Message($"[Ukrainify] VERIFY backstories {gender}: {core} of core, {bad} unresolved, {capitals} with a capital after a colon");
            }
        }
    }

    [HarmonyLib.HarmonyPatch(typeof(RimWorld.MainMenuDrawer), nameof(RimWorld.MainMenuDrawer.Init))]
    [HarmonyLib.HarmonyPriority(HarmonyLib.Priority.Last)]
    public static class VerifyMenu
    {
        public static void Postfix()
        {
            try { Verify.Filters(); }
            catch (System.Exception e) { Log.Message("[Ukrainify] VERIFY filters failed: " + e); }
            Log.Message($"[Ukrainify] VERIFY firstLaunchDialog={Find.WindowStack.IsOpen<FirstLaunchDialog>()} done={UkrainifyMod.Settings.firstLaunchDone}");
        }
    }
}
#endif
