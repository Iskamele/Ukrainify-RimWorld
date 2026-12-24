# Prototype: Harmony override of the Ukrainian language (2026-12-16)

Game: RimWorld 1.7.5041 rev1065, macOS, Waylith CLR (.NET 10.0.15), 191 mods active.
Mod built for `net10.0` against `Krafs.Rimworld.Ref` 1.7.5028 and `Lib.Harmony` 2.4.3.

## What works

- **Patch point.** A Harmony postfix on `Verse.LoadedLanguage.LoadData` runs once per
  loaded language (Ukrainian, then English as the default language) and before
  `InjectIntoData_AfterImpliedDefs`. Harmony is applied in the `Mod` subclass
  constructor, which runs before language data loads.
- **Keyed.** `keyedReplacements` is `Dictionary<string, LoadedLanguage.KeyedReplacement>`;
  setting `.value` of an existing entry wins. `"ClickToJumpToProblem".Translate()`
  returned our text.
- **DefInjected.** `defInjections` is a list of `DefInjectionPackage`; its
  `injections` is `Dictionary<string, DefInjectionPackage.DefInjection>`. Setting
  `.injection` (and `isPlaceholder = false`) before injection wins:
  `ThingDefOf.Beer.label` was our text. No duplicate-key errors: nothing goes
  through the file loader.
- **Gender.** `LanguageWordInfo.genders` (private) is `Dictionary<string, Gender>`,
  keyed by lower case. Adding `тестпиво → Female` made
  `WordInfo.ResolveGender("ТЕСТпиво")` return Female.
- **Case.** `WordInfo.GetLookupTable("Case")` returns `Dictionary<string, string[]>`
  (key lower case, forms in Case.txt column order). Adding a row made
  `"Випити {lookup: {0}; Case; 3}".Formatted(label)` use our accusative.
  Do not call `GetLookupTable("case")` (lower case): it creates a second, empty
  table.
- No error or warning from this mod in `Player.log`. Non-Ukrainian languages are
  left alone.

## Findings

- **The official Ukrainian Case table is empty in game.** `GetLookupTable("Case")`
  has 0 rows before and after loading, and `{lookup: амброзія; Case; 3}` gives
  «амброзія», not «амброзію». The official `WordInfo/Case.txt` (2914 lines) does
  not reach the game on this build: every `{lookup}` declension of the official
  translation falls back to the nominative. To verify on Windows. Our sets fill
  the same table, so they decline whatever the cause.
- **Mods folder moved.** Since 1.7.5041 the game reads mods from
  `RimWorld.app/Mods/` (next to `RimWorld.app/Data/`). RimSort's `local_folder`
  still points at `RimWorld/Mods/`, which the game no longer reads. `build.py
  --install` must link into the folder next to the game's `Data/`.
- **Log location** on this build: `~/Library/Application Support/Ludeon Studios/RimWorld by Ludeon Studios/Logs/Player.log`.
- Checks were done through the game's own API in the log (`Translate`,
  `ThingDef.label`, `Formatted` with lookup), not by screenshots.

## For Task 6

- Apply in a `LoadData` postfix for `folderName` starting with `Ukrainian`.
- `DefDatabase` is still empty at that point. A path the official translation lacks can only be
  checked and added later: prefixes on `InjectIntoData_BeforeImpliedDefs` and `_AfterImpliedDefs`.
- Keyed: overwrite or add `KeyedReplacement { key, value }`.
- DefInjected: find or create the `DefInjectionPackage` for the def type
  (`GenTypes.GetTypeInAnyAssembly(defTypeName)`), overwrite or add `DefInjection`.
  Full lists (`rulesStrings`) go to `fullListInjection` (to check).
- WordInfo: `genders[label.ToLower()] = gender`; `GetLookupTable("Case")[label.ToLower()] = forms`.
