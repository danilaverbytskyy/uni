package credit;

import credit.CreditModel.RiskRequest;

public final class RiskAgent extends CreditAgent {
    @Override
    protected void setup() {
        serve(ASSESSMENT, RiskRequest.class,
                request -> CreditModel.assess(request.application(), request.offer()));
    }
}
