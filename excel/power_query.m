let
    Source = Csv.Document(File.Contents("grade_summary.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"grade", type text}, {"loans", Int64.Type}, {"avg_apr", type number},
        {"default_rate", type number}, {"avg_lgd", type number}, {"funded", type number}}),
    AprAsRate = Table.TransformColumns(Typed, {{"avg_apr", each _ / 100, type number}}),
    ExpectedLoss = Table.AddColumn(AprAsRate, "expected_loss_rate", each [default_rate] * [avg_lgd] / 1.5, type number)
in
    ExpectedLoss
