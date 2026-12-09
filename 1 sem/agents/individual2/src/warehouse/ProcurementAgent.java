package warehouse;

import warehouse.Supply.Category;
import warehouse.Supply.Delivery;
import warehouse.Supply.Order;

import java.util.Map;

public final class ProcurementAgent extends SupplyAgent {
    private Map<Category, String> suppliers;

    @Override
    protected void setup() {
        @SuppressWarnings("unchecked")
        Map<Category, String> directory = (Map<Category, String>) getArguments()[0];
        suppliers = directory;
        respond(REPLENISH, Order.class, this::procure);
    }

    private Delivery procure(Order order) {
        String supplier = suppliers.get(order.category());
        if (supplier == null) {
            throw new IllegalStateException("Нет поставщика для категории " + order.category().label);
        }
        System.out.printf("Агент снабжения → %s: %s%n", supplier, order.products());
        Delivery delivery = request(supplier, SHIP, order, Delivery.class);
        delivery.verify(order);
        System.out.printf("Агент снабжения → менеджер: поступление «%s»%n", order.category().label);
        return delivery;
    }
}
