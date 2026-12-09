package credit;

import jade.core.AID;
import jade.core.Agent;
import jade.core.behaviours.CyclicBehaviour;
import jade.lang.acl.ACLMessage;
import jade.lang.acl.MessageTemplate;

import java.io.IOException;
import java.io.Serializable;
import java.util.Objects;
import java.util.UUID;
import java.util.function.Function;

abstract class CreditAgent extends Agent {
    static final String BROKER = "credit-broker";
    static final String RISK = "risk";
    static final String SCORING = "scoring";
    static final String BANK_SERVICE = "bank-credit-offer";
    static final String SUBMISSION = "credit-application";
    static final String DECISION = "credit-decision";
    static final String TERMS = "bank-terms";
    static final String ASSESSMENT = "risk-assessment";
    static final String SCORE = "enterprise-score";
    static final String AWARD = "bank-award";
    static final long TIMEOUT_MS = 5_000;

    static AID local(String name) {
        return new AID(name, AID.ISLOCALNAME);
    }

    static <T> T content(ACLMessage message, Class<T> type) {
        try {
            return type.cast(message.getContentObject());
        } catch (Exception e) {
            throw new IllegalStateException("Некорректное сообщение «" + message.getConversationId() + "»", e);
        }
    }

    static void putContent(ACLMessage message, Serializable value) {
        try {
            message.setContentObject(value);
        } catch (IOException e) {
            throw new IllegalStateException("Не удалось записать содержимое сообщения", e);
        }
    }

    <T> T request(AID receiver, String service, Serializable payload, Class<T> responseType) {
        ACLMessage request = new ACLMessage(ACLMessage.REQUEST);
        request.addReceiver(receiver);
        request.setConversationId(service);
        String token = UUID.randomUUID().toString();
        request.setReplyWith(token);
        putContent(request, payload);
        send(request);

        MessageTemplate template = MessageTemplate.and(MessageTemplate.MatchConversationId(service),
                MessageTemplate.MatchInReplyTo(token));
        ACLMessage reply = blockingReceive(template, TIMEOUT_MS);
        if (reply == null) {
            throw new IllegalStateException("Нет ответа от " + receiver.getLocalName() + " на " + service);
        }
        if (!Objects.equals(receiver.getLocalName(), reply.getSender().getLocalName())
                || reply.getPerformative() != ACLMessage.INFORM) {
            throw new IllegalStateException("Сбой " + service + ": " + reply.getContent());
        }
        return content(reply, responseType);
    }

    <T> void serve(String service, Class<T> type, Function<T, ? extends Serializable> handler) {
        MessageTemplate template = MessageTemplate.and(MessageTemplate.MatchConversationId(service),
                MessageTemplate.MatchPerformative(ACLMessage.REQUEST));
        addBehaviour(new CyclicBehaviour(this) {
            @Override
            public void action() {
                ACLMessage request = receive(template);
                if (request == null) {
                    block();
                    return;
                }
                ACLMessage reply = request.createReply();
                try {
                    putContent(reply, handler.apply(content(request, type)));
                    reply.setPerformative(ACLMessage.INFORM);
                } catch (RuntimeException e) {
                    reply.setPerformative(ACLMessage.FAILURE);
                    reply.setContent(e.getMessage());
                }
                send(reply);
            }
        });
    }
}
