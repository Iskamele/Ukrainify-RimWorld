using System;
using System.IO;
using System.Linq;
using Ukrainify;
using Xunit;

public class SetCatalogTests : IDisposable
{
    readonly string dir = Directory.CreateTempSubdirectory().FullName;

    public void Dispose() => Directory.Delete(dir, true);

    void Set(string id, string package, string name)
    {
        Directory.CreateDirectory(Path.Combine(dir, id));
        File.WriteAllText(Path.Combine(dir, id, "set.xml"), $"<Set><id>{id}</id><packageId>{package}</packageId><name>{name}</name></Set>");
    }

    [Fact]
    public void test_the_game_comes_first_then_mods_by_name()
    {
        Set("zoo", "a.zoo", "Alpha Zoo");
        Set("lamps", "b.lamps", "Lamps &amp; Co");
        Set("ideology", "ludeon.rimworld.ideology", "Ideology");
        Set("core", "ludeon.rimworld", "Core");
        var sets = SetCatalog.Read(dir);
        Assert.Equal(new[] { "core", "ideology", "zoo", "lamps" }, sets.Select(s => s.Id));
        Assert.Equal("Lamps & Co", sets.Last().Name);
        Assert.Equal("b.lamps", sets.Last().PackageId);
        Assert.Equal(new[] { false, false, true, true }, sets.Select(s => s.IsMod));
    }

    [Fact]
    public void test_no_folder_no_sets() => Assert.Empty(SetCatalog.Read(Path.Combine(dir, "none")));
}
