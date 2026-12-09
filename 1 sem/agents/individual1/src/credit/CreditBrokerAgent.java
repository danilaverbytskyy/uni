package credit;

import credit.CreditModel.Application;
import credit.CreditModel.Assessment;
import credit.CreditModel.Contract;
import credit.CreditModel.Decision;
import credit.CreditModel.Offer;
import credit.CreditModel.RiskRequest;
import credit.CreditModel.Score;
import jade.core.AID;
import jade.core.behaviours.OneShotBehaviour;
import jade.domain.DFService;
import jade.domain.FIPAAgentManagement.DFAgentDescription;
import jade.domain.FIPAAgentManagement.ServiceDescription;
import jade.domain.FIPAException;
import jade.lang.acl.ACLMessage;
import jade.lang.acl.MessageTemplate;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.CompletableFuture;

public final class CreditBrokerAgent extends CreditAgent {
    private record Submission(AID borrower, Application application) {}
    private record RegisteredOffer(AID bank, Offer offer) {}
    private record Candidate(Submission submission, Score score) {}

    private static final Comparator<Candidate> RANKING = Comparator
            .<Candidate>comparingLong(candidate -> candidate.score().annualProfit()).reversed()
            .thenComparing(Comparator.comparingLong((Candidate candidate) ->
                    candidate.score().monthlyRevenue()).reversed())
            .thenComparingInt(candidate -> candidate.submission().application().id());

    @Override
    protected void setup() {
        int expectedApplications = (Integer) getArguments()[0];
        int expectedBanks = (Integer) getArguments()[1];
        CompletableFuture<?> completion = (CompletableFuture<?>) getArguments()[2];
        addBehaviour(new OneShotBehaviour(this) {
            @Override
            public void action() {
                try {
                    matchApplications(expectedApplications, expectedBanks);
                    completion.complete(null);
                } catch (RuntimeException | FIPAException e) {
                    completion.completeExceptionally(e);
                }
            }
        });
    }

    private void matchApplications(int expectedApplications, int expectedBanks) throws FIPAException {
        Map<Integer, Submission> submissions = collectApplications(expectedApplications);
        Map<Integer, RegisteredOffer> offers = collectOffers();
        if (offers.size() != expectedBanks) {
            throw new IllegalStateException("Ожидалось предложений банков: " + expectedBanks
                    + ", найдено: " + offers.size());
        }

        Map<Integer, Score> scores = new HashMap<>();
        Map<Integer, Contract> contracts = new HashMap<>();
        Map<Integer, List<String>> reasons = new HashMap<>();
        submissions.keySet().forEach(id -> reasons.put(id, new ArrayList<>()));

        for (RegisteredOffer registered : offers.values()) {
            Offer offer = registered.offer();
            var candidates = new ArrayList<Candidate>();
            for (Submission submission : submissions.values()) {
                Application application = submission.application();
                int id = application.id();
                if (contracts.containsKey(id)) {
                    continue;
                }

                Assessment assessment = request(local(RISK), ASSESSMENT,
                        new RiskRequest(application, offer), Assessment.class);
                String bankLabel = "банк №" + offer.bankId() + ": ";
                if (!assessment.eligible()) {
                    reasons.get(id).add(bankLabel + String.join(", ", assessment.reasons()));
                    continue;
                }

                Score score = scores.computeIfAbsent(id,
                        ignored -> request(local(SCORING), SCORE, application, Score.class));
                if (score.monthlyRevenue() == null) {
                    reasons.get(id).add(bankLabel + "нет месячного валового дохода для скоринга");
                    continue;
                }
                candidates.add(new Candidate(submission, score));
            }
            if (candidates.isEmpty()) {
                continue;
            }

            candidates.sort(RANKING);
            Application winner = candidates.getFirst().submission().application();
            Contract contract = request(registered.bank(), AWARD, winner, Contract.class);
            contracts.put(winner.id(), contract);
            for (Candidate candidate : candidates.subList(1, candidates.size())) {
                int id = candidate.submission().application().id();
                reasons.get(id).add("банк №" + offer.bankId() + ": выбрано предприятие №" + winner.id());
            }
        }

        for (Submission submission : submissions.values()) {
            int id = submission.application().id();
            Contract contract = contracts.get(id);
            ACLMessage reply = new ACLMessage(contract == null ? ACLMessage.REFUSE : ACLMessage.INFORM);
            reply.setConversationId(DECISION);
            reply.addReceiver(submission.borrower());
            putContent(reply, new Decision(contract, String.join("; ", reasons.get(id))));
            send(reply);
        }
    }

    private Map<Integer, Submission> collectApplications(int expected) {
        Map<Integer, Submission> submissions = new TreeMap<>();
        MessageTemplate template = MessageTemplate.and(MessageTemplate.MatchConversationId(SUBMISSION),
                MessageTemplate.MatchPerformative(ACLMessage.REQUEST));
        while (submissions.size() < expected) {
            ACLMessage message = blockingReceive(template, TIMEOUT_MS);
            if (message == null) {
                throw new IllegalStateException("Не получены все заявки: " + submissions.size() + "/" + expected);
            }
            Application application = content(message, Application.class);
            Submission submission = new Submission(message.getSender(), application);
            Submission previous = submissions.putIfAbsent(application.id(), submission);
            if (previous != null && !previous.equals(submission)) {
                throw new IllegalStateException("Повторяющийся номер заявки: " + application.id());
            }
        }
        return submissions;
    }

    private Map<Integer, RegisteredOffer> collectOffers() throws FIPAException {
        var template = new DFAgentDescription();
        var service = new ServiceDescription();
        service.setType(BANK_SERVICE);
        template.addServices(service);

        Map<Integer, RegisteredOffer> offers = new TreeMap<>();
        for (DFAgentDescription description : DFService.search(this, template)) {
            AID bank = description.getName();
            Offer offer = request(bank, TERMS, "", Offer.class);
            if (offers.putIfAbsent(offer.bankId(), new RegisteredOffer(bank, offer)) != null) {
                throw new IllegalStateException("Повторяющийся номер банка: " + offer.bankId());
            }
        }
        return offers;
    }
}
