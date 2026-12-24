using Ukrainify;
using Xunit;

public class SetDataTests : IDisposable
{
    readonly string dir = Directory.CreateTempSubdirectory("ukr").FullName;

    public SetDataTests()
    {
        File.WriteAllText(Path.Combine(dir, "Keyed.xml"),
            "<?xml version='1.0' encoding='utf-8'?>\n<Keyed><li k=\"A\">А &amp; &lt;Б&gt;</li><li k=\"N\">Один\\nДва</li></Keyed>");
        File.WriteAllText(Path.Combine(dir, "DefInjected.xml"),
            "<?xml version='1.0' encoding='utf-8'?>\n<DefInjected>" +
            "<li t=\"ThingDef\" p=\"Beer.label\">Пиво</li>" +
            "<li t=\"ThingDef\" p=\"Beer.description\">А\\n\\nБ</li>" +
            "<li t=\"ResearchProjectDef\" p=\"Ship.rules.rulesStrings\"><v>a-&gt;б</v><v>c-&gt;г</v></li>" +
            "</DefInjected>");
        File.WriteAllText(Path.Combine(dir, "Strings.xml"),
            "<?xml version='1.0' encoding='utf-8'?>\n<Strings><li f=\"Words/Nouns/Animals\"><v>кіт</v><v>кіт</v><v>вовк</v></li></Strings>");
        File.WriteAllText(Path.Combine(dir, "Case.txt"), "пиво;пиво;пива;пиву;пиво;пивом;пиві\n");
        File.WriteAllText(Path.Combine(dir, "Plural.txt"), "граната;гранати;гранат\n");
        Directory.CreateDirectory(Path.Combine(dir, "Gender"));
        File.WriteAllText(Path.Combine(dir, "Gender", "Neuter.txt"), "пиво\n");
    }

    public void Dispose() => Directory.Delete(dir, true);

    [Fact]
    public void test_loads_every_part()
    {
        var data = SetData.Load(dir);
        Assert.Equal("А & <Б>", data.Keyed["A"]);
        Assert.Equal(("ThingDef", "Beer.label", "Пиво"), data.Defs.First());
        var list = data.Lists.Single();
        Assert.Equal(("ResearchProjectDef", "Ship.rules.rulesStrings"), (list.Type, list.Path));
        Assert.Equal(new[] { "a->б", "c->г" }, list.Items);
        Assert.Equal(new[] { "пиво", "пива", "пиву", "пиво", "пивом", "пиві" }, data.Case["пиво"]);
        Assert.Equal("Neuter", data.Genders["пиво"]);
    }

    [Fact]
    public void test_word_lists()
    {
        Assert.Equal(new[] { "кіт", "кіт", "вовк" }, SetData.Load(dir).Strings["Words/Nouns/Animals"]);
    }

    [Fact]
    public void test_plurals()
    {
        Assert.Equal(new[] { "гранати", "гранат" }, SetData.Load(dir).Plurals["граната"]);
    }

    [Theory]
    [InlineData(-1, "гранати")]
    [InlineData(1, "граната")]
    [InlineData(3, "гранати")]
    [InlineData(5, "гранат")]
    [InlineData(11, "гранат")]
    [InlineData(12, "гранат")]
    [InlineData(21, "граната")]
    [InlineData(22, "гранати")]
    [InlineData(0, "гранат")]
    public void test_form_for_a_number(int count, string expected) =>
        Assert.Equal(expected, SetData.ForCount("граната", new[] { "гранати", "гранат" }, count));

    [Theory]
    [InlineData("граната", "гранати")]
    [InlineData("Граната", "Гранати")]
    [InlineData("Ерун-граната", "Ерун-гранати")]
    [InlineData("Ерун-невідоме", null)]
    [InlineData("невідоме", null)]
    public void test_plural_of_a_word_or_of_its_last_part(string word, string expected) =>
        Assert.Equal(expected, SetData.Load(dir).Pluralize(word, -1));

    [Fact]
    public void test_line_breaks_become_real()
    {
        var data = SetData.Load(dir);
        Assert.Equal("Один\nДва", data.Keyed["N"]);
        Assert.Equal("А\n\nБ", data.Defs.Single(d => d.Path == "Beer.description").Text);
    }

    [Fact]
    public void test_missing_files_give_empty_set()
    {
        var empty = Directory.CreateTempSubdirectory("ukr-empty").FullName;
        var data = SetData.Load(empty);
        Assert.Empty(data.Keyed);
        Assert.Empty(data.Defs);
        Assert.Empty(data.Case);
        Assert.Empty(data.Strings);
        Directory.Delete(empty);
    }
}
