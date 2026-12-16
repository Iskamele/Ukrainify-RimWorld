using Ukrainify;
using Xunit;

public class SetSelectorTests
{
    static readonly SetInfo[] Available =
    {
        new SetInfo("core", "ludeon.rimworld"),
        new SetInfo("royalty", "ludeon.rimworld.royalty"),
        new SetInfo("anomaly", "ludeon.rimworld.anomaly"),
    };

    static IReadOnlyList<string> Select(string lang = "Ukrainian (Українська)", bool enabled = true,
        Dictionary<string, bool> sets = null, Func<string, bool> isActive = null) =>
        SetSelector.Select(Available, isActive ?? (_ => true), enabled, sets ?? new Dictionary<string, bool>(), lang);

    [Fact] public void test_all_on_by_default() =>
        Assert.Equal(new[] { "core", "royalty", "anomaly" }, Select());

    [Fact] public void test_not_ukrainian_noop() => Assert.Empty(Select(lang: "English"));

    [Fact] public void test_legacy_ukrainian_folder_name() => Assert.NotEmpty(Select(lang: "Ukrainian"));

    [Fact] public void test_master_off_noop() => Assert.Empty(Select(enabled: false));

    [Fact] public void test_absent_dlc_sets_skipped() =>
        Assert.Equal(new[] { "core", "royalty" }, Select(isActive: id => id != "ludeon.rimworld.anomaly"));

    [Fact] public void test_disabled_set_skipped() =>
        Assert.Equal(new[] { "core", "anomaly" }, Select(sets: new Dictionary<string, bool> { ["royalty"] = false }));

    [Fact] public void test_new_set_defaults_on() =>
        Assert.Contains("anomaly", Select(sets: new Dictionary<string, bool> { ["royalty"] = true }));
}
