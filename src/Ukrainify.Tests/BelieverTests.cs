using Ukrainify;
using Xunit;

public class BelieverTests
{
    [Theory]
    [InlineData("Ідеолог", "ідеолог")]
    [InlineData("Ново-тантрист", "ново-тантрист")]
    [InlineData("Ерун-вірянин", "Ерун-вірянин")]
    [InlineData("", "")]
    [InlineData(null, null)]
    public void test_a_common_noun_starts_small_a_deity_keeps_its_capital(string word, string expected) =>
        Assert.Equal(expected, Believer.Lower(word, new[] { "Мавілла", "Ерун" }));
}
