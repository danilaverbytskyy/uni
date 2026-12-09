package warehouse;

import java.io.Serializable;
import java.util.List;

final class Supply {
    static final int LOW_STOCK = 10;
    static final int MIN_LOW_PRODUCTS = 3;
    static final int DELIVERY_SIZE = 100;

    private Supply() {}

    enum Category {
        BAKERY("Хлебобулочные изделия", "Хлеб", "Батон", "Булочки", "Сушки"),
        GROCERIES("Бакалея", "Мука", "Сахар", "Макароны", "Соль"),
        GRAINS("Крупы", "Рис", "Гречка", "Пшено", "Перловка"),
        MEAT("Мясо", "Говядина", "Свинина", "Курица", "Индейка"),
        DAIRY("Молочные изделия", "Молоко", "Кефир", "Творог", "Сметана"),
        VEGETABLES("Овощи", "Картофель", "Морковь", "Капуста", "Свёкла");

        final String label;
        final List<String> products;

        Category(String label, String... products) {
            this.label = label;
            this.products = List.of(products);
        }
    }

    record Order(Category category, List<String> products) implements Serializable {
        Order {
            products = List.copyOf(products);
            if (products.size() < MIN_LOW_PRODUCTS
                    || products.stream().distinct().count() != products.size()
                    || !category.products.containsAll(products)) {
                throw new IllegalArgumentException("Некорректный список товаров для " + category.label);
            }
        }
    }

    record Line(String product, int quantity) implements Serializable {}

    record Delivery(Category category, List<Line> lines) implements Serializable {
        Delivery {
            lines = List.copyOf(lines);
        }

        void verify(Order order) {
            List<String> products = lines.stream().map(Line::product).toList();
            if (category != order.category() || lines.size() != order.products().size()
                    || !products.containsAll(order.products())
                    || lines.stream().anyMatch(line -> line.quantity() != DELIVERY_SIZE)) {
                throw new IllegalStateException("Поставка не соответствует заявке: " + order);
            }
        }
    }
}
