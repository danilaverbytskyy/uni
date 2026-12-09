package warehouse;

import jade.core.AID;
import jade.core.Agent;
import jade.core.behaviours.CyclicBehaviour;
import jade.lang.acl.ACLMessage;
import jade.lang.acl.MessageTemplate;

import java.io.IOException;
import java.io.Serializable;
import java.util.UUID;
import java.util.function.Function;

abstract class SupplyAgent extends Agent {
    static final String PROCUREMENT = "procurement";
    static final String REPLENISH = "replenish";
    static final String SHIP = "ship";
    private static final long TIMEOUT_MS = 5_000;

    <T> T request(String agent, String conversation, Serializable data, Class<T> type) {
        AID receiver = new AID(agent, AID.ISLOCALNAME);
        String token = UUID.randomUUID().toString();
        ACLMessage message = new ACLMessage(ACLMessage.REQUEST);
        message.addReceiver(receiver);
        message.setConversationId(conversation);
        message.setReplyWith(token);
        write(message, data);
        send(message);

        MessageTemplate template = MessageTemplate.and(MessageTemplate.MatchSender(receiver),
                MessageTemplate.and(MessageTemplate.MatchConversationId(conversation),
                        MessageTemplate.MatchInReplyTo(token)));
        ACLMessage response = blockingReceive(template, TIMEOUT_MS);
        if (response == null) {
            throw new IllegalStateException("Нет ответа от " + agent);
        }
        if (response.getPerformative() != ACLMessage.INFORM) {
            throw new IllegalStateException(agent + ": " + response.getContent());
        }
        return read(response, type);
    }

    <T> void respond(String conversation, Class<T> type, Function<T, ? extends Serializable> handler) {
        MessageTemplate template = MessageTemplate.and(MessageTemplate.MatchConversationId(conversation),
                MessageTemplate.MatchPerformative(ACLMessage.REQUEST));
        addBehaviour(new CyclicBehaviour(this) {
            @Override
            public void action() {
                ACLMessage message = receive(template);
                if (message == null) {
                    block();
                    return;
                }
                ACLMessage response = message.createReply();
                try {
                    write(response, handler.apply(read(message, type)));
                    response.setPerformative(ACLMessage.INFORM);
                } catch (RuntimeException e) {
                    response.setPerformative(ACLMessage.FAILURE);
                    response.setContent(e.getMessage());
                }
                send(response);
            }
        });
    }

    private static <T> T read(ACLMessage message, Class<T> type) {
        try {
            return type.cast(message.getContentObject());
        } catch (Exception e) {
            throw new IllegalStateException("Некорректное содержимое " + message.getConversationId(), e);
        }
    }

    private static void write(ACLMessage message, Serializable data) {
        try {
            message.setContentObject(data);
        } catch (IOException e) {
            throw new IllegalStateException("Не удалось сформировать " + message.getConversationId(), e);
        }
    }
}
