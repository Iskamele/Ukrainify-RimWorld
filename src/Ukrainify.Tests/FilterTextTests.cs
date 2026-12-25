using Ukrainify;
using Xunit;

public class FilterTextTests
{
    [Theory]
    [InlineData("{WORKER_labelShort} зазнає невдачі, будуючи {lookup: {0}; Case; 3}.", "{WORKER_labelShort} зазнає невдачі, будуючи {0}.")]
    [InlineData("{PAWN_gender ? Він : Вона} іде до {lookup: {PLACE_label}; Case; 1}!", "{0} іде до {0}!")]
    [InlineData("{0} і {PAWN_nameDef}", "{0} і {PAWN_nameDef}")]
    [InlineData("Незакрита {lookup: {0}; Case", "Незакрита {lookup: {0}; Case")]
    [InlineData("Без дужок", "Без дужок")]
    [InlineData(null, null)]
    public void test_constructions_with_spaces_become_a_plain_placeholder(string text, string expected) => Assert.Equal(expected, FilterText.Simplify(text));
}
