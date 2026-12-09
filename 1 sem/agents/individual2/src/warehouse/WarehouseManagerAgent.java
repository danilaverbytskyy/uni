package warehouse;

import jade.core.behaviours.OneShotBehaviour;
import warehouse.Supply.Category;
import warehouse.Supply.Delivery;
import warehouse.Supply.Line;
import warehouse.Supply.Order;

import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.concurrent.CompletableFuture;

public final class WarehouseManagerAgent extends SupplyAgent {
    private final Map<Category, Map<String, Integer>> inventory = new EnumMap<>(Category.class);
    private int consumed;
    private int received;
    private int deliveries;

    @Override
    protected void setup() {
        long seed = (Long) getArguments()[0];
        int rounds = (Integer) getArguments()[1];
        @SuppressWarnings("unchecked")
        CompletableFuture<Void> finished = (CompletableFuture<Void>) getArguments()[2];
        addBehaviour(new OneShotBehaviour(this) {
            @Override
            public void action() {
                try {
                    simulate(new Random(seed), rounds);
                    finished.complete(null);
                } catch (RuntimeException e) {
                    finished.completeExceptionally(e);
                }
            }
        });
    }

    private void simulate(Random random, int rounds) {
        for (Category category : Category.values()) {
            Map<String, Integer> stock = new LinkedHashMap<>();
            for (String product : category.products) {
                stock.put(product, random.nextInt(14, 25));
            }
            inventory.put(category, stock);
        }
        int initial = total();
        printStock("Начальные остатки");

        for (int round = 1; round <= rounds; round++) {
            for (Category category : Category.values()) {
                consume(inventory.get(category), random);
            }
            for (Category category : Category.values()) {
                replenishIfNeeded(category, round);
            }
        }

        printStock("Конечные остатки");
        System.out.printf("Итого: поставок=%d, начальный остаток=%d, расход=%d, приход=%d, остаток=%d%n",
                deliveries, initial, consumed, received, total());
    }

    private void consume(Map<String, Integer> stock, Random random) {
        stock.replaceAll((product, quantity) -> {
            int amount = Math.min(quantity, random.nextInt(6));
            consumed += amount;
            return quantity - amount;
        });
    }

    private void replenishIfNeeded(Category category, int round) {
        Map<String, Integer> stock = inventory.get(category);
        List<String> low = category.products.stream()
                .filter(product -> stock.get(product) <= Supply.LOW_STOCK).toList();
        if (low.size() < Supply.MIN_LOW_PRODUCTS) {
            return;
        }

        System.out.printf("Раунд %d. Менеджер → агент снабжения. «%s»: %s%n", round,
                category.label, low.stream().map(product -> product + "=" + stock.get(product)).toList());
        Order order = new Order(category, low);
        Delivery delivery = request(PROCUREMENT, REPLENISH, order, Delivery.class);
        delivery.verify(order);
        for (Line line : delivery.lines()) {
            int before = stock.get(line.product());
            int after = before + line.quantity();
            stock.put(line.product(), after);
            received += line.quantity();
            System.out.printf("  %s: %d + %d = %d%n", line.product(), before, line.quantity(), after);
        }
        deliveries++;
    }

    private int total() {
        return inventory.values().stream().flatMap(stock -> stock.values().stream())
                .mapToInt(Integer::intValue).sum();
    }

    private void printStock(String title) {
        System.out.println(title + ":");
        inventory.forEach((category, stock) -> System.out.printf("  %s: %s%n", category.label, stock));
    }
}
