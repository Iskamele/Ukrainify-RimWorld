using Ukrainify;
using Xunit;

public class JobReportTests
{
    [Fact] public void test_target_goes_inside_the_lookup() =>
        Assert.Equal("Переносить {lookup: штурмова гвинтівка; Case; 3} до TargetB.",
            JobReport.Expand("Переносить {lookup: TargetA; Case; 3} до TargetB.", "штурмова гвинтівка", "полиця", ""));

    [Fact] public void test_every_target() =>
        Assert.Equal("{lookup: а; Case; 1} {lookup: б; Case; 2} {lookup:в; Case; 3}",
            JobReport.Expand("{lookup: TargetA; Case; 1} {lookup: TargetB; Case; 2} {lookup:TargetC; Case; 3}", "а", "б", "в"));

    [Fact] public void test_text_without_lookup_untouched() =>
        Assert.Equal("Їсть TargetA.", JobReport.Expand("Їсть TargetA.", "пиво", null, null));

    [Fact] public void test_label_that_would_break_the_lookup_stays_out() =>
        Assert.Equal("Бере TargetA.", JobReport.Expand("Бере {lookup: TargetA; Case; 3}.", "дивна; {річ}", "", ""));

    [Fact] public void test_null_text() => Assert.Null(JobReport.Expand(null, "а", "б", "в"));
}
