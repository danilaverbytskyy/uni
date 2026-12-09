package credit;

import credit.CreditModel.Application;
import credit.CreditModel.Score;

public final class ScoringAgent extends CreditAgent {
    @Override
    protected void setup() {
        serve(SCORE, Application.class,
                application -> new Score(application.annualProfit(), application.monthlyRevenue()));
    }
}
