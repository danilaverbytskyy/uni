package credit;

import credit.CreditModel.Application;
import credit.CreditModel.Contract;
import credit.CreditModel.Offer;
import jade.domain.DFService;
import jade.domain.FIPAAgentManagement.DFAgentDescription;
import jade.domain.FIPAAgentManagement.ServiceDescription;
import jade.domain.FIPAException;

import java.util.concurrent.CountDownLatch;

public final class BankLenderAgent extends CreditAgent {
    private Offer offer;
    private Contract contract;
    private boolean registered;

    @Override
    protected void setup() {
        offer = (Offer) getArguments()[0];
        CountDownLatch ready = (CountDownLatch) getArguments()[1];
        try {
            DFAgentDescription description = new DFAgentDescription();
            description.setName(getAID());
            ServiceDescription service = new ServiceDescription();
            service.setType(BANK_SERVICE);
            service.setName(getLocalName());
            description.addServices(service);
            DFService.register(this, description);
            registered = true;
            serve(TERMS, String.class, ignored -> offer);
            serve(AWARD, Application.class, this::issueCredit);
            ready.countDown();
        } catch (FIPAException e) {
            System.err.println("Не удалось зарегистрировать " + getLocalName() + ": " + e.getMessage());
            doDelete();
        }
    }

    private Contract issueCredit(Application application) {
        if (contract != null) {
            if (contract.application().equals(application)) {
                return contract;
            }
            throw new IllegalStateException("Банк уже выдал кредит");
        }
        if (!CreditModel.assess(application, offer).eligible() || application.monthlyRevenue() == null) {
            throw new IllegalArgumentException("Заявка не удовлетворяет условиям банка");
        }
        contract = Contract.create(application, offer);
        return contract;
    }

    @Override
    protected void takeDown() {
        if (registered) {
            try {
                DFService.deregister(this);
            } catch (FIPAException e) {
                System.err.println("Не удалось снять регистрацию " + getLocalName());
            }
        }
    }
}
