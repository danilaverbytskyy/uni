package warehouse;

import warehouse.Supply.Category;
import warehouse.Supply.Delivery;
import warehouse.Supply.Line;
import warehouse.Supply.Order;

import java.util.Set;

public final class SupplierAgent extends SupplyAgent {
    private Set<Category> categories;

    @Override
    protected void setup() {
        categories = Set.of((Category[]) getArguments()[0]);
        System.out.printf("Поставщик %s: %s%n", getLocalName(),
                categories.stream().sorted().map(category -> category.label).toList());
        respond(SHIP, Order.class, this::ship);
    }

    private Delivery ship(Order order) {
        if (!categories.contains(order.category())) {
            throw new IllegalArgumentException("Категория отсутствует в ассортименте: " + order.category().label);
        }
        System.out.printf("%s → агент снабжения: %s, по %d ед.%n", getLocalName(),
                order.products(), Supply.DELIVERY_SIZE);
        return new Delivery(order.category(), order.products().stream()
                .map(product -> new Line(product, Supply.DELIVERY_SIZE)).toList());
    }
}
