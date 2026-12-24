using Ukrainify;
using Xunit;

public class CapitalMarkTests
{
    [Theory]
    [InlineData("Океан ↑нотгалла", "Океан Нотгалла")]
    [InlineData("Море ↑↑їжака", "Море Їжака")]
    [InlineData("↑«вовк» і ко", "«Вовк» і ко")]
    [InlineData("Без позначки", "Без позначки")]
    [InlineData("Кінець ↑", "Кінець ")]
    [InlineData(null, null)]
    public void test_marked_word_gets_a_capital(string text, string expected) => Assert.Equal(expected, CapitalMark.Apply(text));
}
