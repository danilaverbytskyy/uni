package credit;

import credit.CreditModel.Application;
import credit.CreditModel.Decision;
import jade.core.behaviours.OneShotBehaviour;
import jade.lang.acl.ACLMessage;
import jade.lang.acl.MessageTemplate;

import java.util.concurrent.CompletableFuture;

public final class EnterpriseBorrowerAgent extends CreditAgent {
    @Override
    protected void setup() {
        Application application = (Application) getArguments()[0];
        @SuppressWarnings("unchecked")
        CompletableFuture<Decision> result = (CompletableFuture<Decision>) getArguments()[1];
        addBehaviour(new OneShotBehaviour(this) {
            @Override
            public void action() {
                try {
                    ACLMessage message = new ACLMessage(ACLMessage.REQUEST);
                    message.setConversationId(SUBMISSION);
                    message.addReceiver(local(BROKER));
                    putContent(message, application);
                    send(message);
                    MessageTemplate template = MessageTemplate.and(
                            MessageTemplate.MatchSender(local(BROKER)),
                            MessageTemplate.MatchConversationId(DECISION));
                    ACLMessage reply = blockingReceive(template, 60_000);
                    if (reply == null) {
                        throw new IllegalStateException("Брокер не прислал решение");
                    }
                    result.complete(content(reply, Decision.class));
                } catch (RuntimeException e) {
                    result.completeExceptionally(e);
                } finally {
                    doDelete();
                }
            }
        });
    }
}
