package credit;

import java.io.Serializable;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.List;

final class CreditModel {
    private CreditModel() {}

    record Application(int id, long amount, long annualProfit, Long monthlyRevenue,
                       long unitCost, BigDecimal dailyOutputThousands) implements Serializable {}

    record Offer(int bankId, long limit, int months) implements Serializable {}

    record Assessment(BigDecimal profitLimit, List<String> reasons) implements Serializable {
        boolean eligible() {
            return reasons.isEmpty();
        }
    }

    record Score(long annualProfit, Long monthlyRevenue) implements Serializable {}

    record RiskRequest(Application application, Offer offer) implements Serializable {}

    record Contract(Application application, Offer offer, List<BigDecimal> payments)
            implements Serializable {
        static Contract create(Application application, Offer offer) {
            long cents = Math.multiplyExact(application.amount(), 100);
            long regularPayment = cents / offer.months();
            long remainder = cents % offer.months();
            List<BigDecimal> payments = new ArrayList<>();
            for (int month = 1; month <= offer.months(); month++) {
                long payment = regularPayment + (month <= remainder ? 1 : 0);
                payments.add(BigDecimal.valueOf(payment, 2));
            }
            return new Contract(application, offer, List.copyOf(payments));
        }
    }

    record Decision(Contract contract, String reason) implements Serializable {}

    static Assessment assess(Application application, Offer offer) {
        BigDecimal numerator = BigDecimal.valueOf(application.annualProfit())
                .multiply(BigDecimal.valueOf(offer.months()));
        BigDecimal profitLimit = numerator.divide(BigDecimal.valueOf(24), 2, RoundingMode.DOWN);
        List<String> reasons = new ArrayList<>();
        if (application.amount() > offer.limit()) {
            reasons.add("сумма превышает лимит банка " + offer.limit());
        }
        if (BigDecimal.valueOf(application.amount()).compareTo(profitLimit) > 0) {
            reasons.add("сумма превышает 50% прибыли за срок (" + profitLimit.toPlainString() + ")");
        }
        return new Assessment(profitLimit, List.copyOf(reasons));
    }

    static List<Application> assignmentApplications() {
        return List.of(
                new Application(1, 1_000_000, 600, null, 4_000, new BigDecimal("3")),
                new Application(2, 2_000_000, 500, null, 2_000, new BigDecimal("2")),
                new Application(3, 1_500_000, 800, null, 4_500, new BigDecimal("2.5")),
                new Application(4, 1_800_000, 300, null, 3_000, new BigDecimal("1.2")));
    }

    static List<Application> demoApplications() {
        return List.of(
                new Application(1, 1_000_000, 3_600_000, 850_000L, 4_000, new BigDecimal("3")),
                new Application(2, 2_000_000, 500, 300_000L, 2_000, new BigDecimal("2")),
                new Application(3, 1_100_000, 4_800_000, 1_200_000L, 4_500, new BigDecimal("2.5")),
                new Application(4, 1_800_000, 300, 450_000L, 3_000, new BigDecimal("1.2")));
    }

    static List<Offer> bankOffers() {
        return List.of(new Offer(1, 1_200_000, 8), new Offer(2, 1_000_000, 10),
                new Offer(3, 1_500_000, 7), new Offer(4, 2_000_000, 6),
                new Offer(5, 2_600_000, 15));
    }
}
