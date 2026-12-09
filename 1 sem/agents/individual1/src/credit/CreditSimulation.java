package credit;

import credit.CreditModel.Application;
import credit.CreditModel.Contract;
import credit.CreditModel.Decision;
import credit.CreditModel.Offer;
import jade.core.Profile;
import jade.core.ProfileImpl;
import jade.core.Runtime;
import jade.wrapper.AgentContainer;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

public final class CreditSimulation {
    private CreditSimulation() {}

    public static void main(String[] args) {
        if (args.length > 1 || (args.length == 1 && !args[0].equals("--demo"))) {
            System.err.println("Использование: ./run.sh [--demo]");
            System.exit(2);
        }

        boolean demo = args.length == 1;
        try {
            run(demo);
        } catch (Exception e) {
            e.printStackTrace(System.err);
            System.exit(1);
        }
        System.exit(0);
    }

    private static void run(boolean demo) throws Exception {
        System.out.println(demo ? "Сценарий: демонстрационные данные" : "Сценарий: исходные данные варианта 7");
        List<Application> applications = demo ? CreditModel.demoApplications() : CreditModel.assignmentApplications();
        List<Offer> offers = CreditModel.bankOffers();
        Profile profile = new ProfileImpl();
        profile.setParameter(Profile.LOCAL_HOST, "127.0.0.1");
        profile.setParameter(Profile.LOCAL_PORT, System.getProperty("credit.port", "1107"));
        profile.setParameter(Profile.NO_MTP, "true");
        AgentContainer container = Runtime.instance().createMainContainer(profile);
        if (container == null) {
            throw new IllegalStateException("Не удалось запустить контейнер JADE");
        }
        try {
            container.createNewAgent(CreditAgent.RISK, RiskAgent.class.getName(), null).start();
            container.createNewAgent(CreditAgent.SCORING, ScoringAgent.class.getName(), null).start();
            var banksReady = new CountDownLatch(offers.size());
            for (Offer offer : offers) {
                container.createNewAgent("bank-" + offer.bankId(), BankLenderAgent.class.getName(),
                        new Object[]{offer, banksReady}).start();
            }
            if (!banksReady.await(10, TimeUnit.SECONDS)) {
                throw new IllegalStateException("Банки не зарегистрировались в DF");
            }

            var brokerDone = new CompletableFuture<Void>();
            container.createNewAgent(CreditAgent.BROKER, CreditBrokerAgent.class.getName(),
                    new Object[]{applications.size(), offers.size(), brokerDone}).start();

            Map<Integer, CompletableFuture<Decision>> decisions = new LinkedHashMap<>();
            for (Application application : applications) {
                var decision = new CompletableFuture<Decision>();
                decisions.put(application.id(), decision);
                container.createNewAgent("enterprise-" + application.id(), EnterpriseBorrowerAgent.class.getName(),
                        new Object[]{application, decision}).start();
            }
            brokerDone.get(45, TimeUnit.SECONDS);
            for (var entry : decisions.entrySet()) {
                printDecision(entry.getKey(), entry.getValue().get(5, TimeUnit.SECONDS));
            }
        } finally {
            container.kill();
        }
    }

    private static void printDecision(int id, Decision decision) {
        Contract contract = decision.contract();
        if (contract == null) {
            System.out.printf("Предприятие №%d: отказ. %s%n", id, decision.reason());
            return;
        }

        System.out.printf("Предприятие №%d: кредит одобрен банком №%d. Сумма: %d, срок: %d мес.%n",
                id, contract.offer().bankId(), contract.application().amount(), contract.offer().months());
        for (int month = 1; month <= contract.payments().size(); month++) {
            System.out.printf("  Месяц %d: %s%n", month, contract.payments().get(month - 1).toPlainString());
        }
    }
}
