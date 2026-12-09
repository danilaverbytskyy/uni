package warehouse;

import jade.core.Profile;
import jade.core.ProfileImpl;
import jade.core.Runtime;
import jade.wrapper.AgentContainer;
import warehouse.Supply.Category;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

public final class WarehouseSimulation {
    private static final Map<String, List<Category>> SUPPLIERS = Map.of(
            "supplier-bakery", List.of(Category.BAKERY, Category.GROCERIES),
            "supplier-farm", List.of(Category.GRAINS, Category.VEGETABLES),
            "supplier-cold", List.of(Category.MEAT, Category.DAIRY));

    private WarehouseSimulation() {}

    public static void main(String[] args) {
        try {
            if (args.length > 2) {
                throw new IllegalArgumentException("Ожидается до двух аргументов");
            }
            long seed = args.length >= 1 ? Long.parseLong(args[0]) : System.currentTimeMillis();
            int rounds = args.length == 2 ? Integer.parseInt(args[1]) : 12;
            if (rounds < 1 || rounds > 1_000) {
                throw new IllegalArgumentException("Число раундов должно быть от 1 до 1000");
            }
            run(seed, rounds);
        } catch (IllegalArgumentException e) {
            System.err.println(e.getMessage());
            System.err.println("Использование: ./run.sh [seed [раунды]]");
            System.exit(2);
        } catch (Exception e) {
            e.printStackTrace(System.err);
            System.exit(1);
        }
        System.exit(0);
    }

    private static void run(long seed, int rounds) throws Exception {
        System.out.printf("Снабжение склада. Вариант 7. Seed=%d, раундов=%d%n", seed, rounds);
        Profile profile = new ProfileImpl();
        profile.setParameter(Profile.LOCAL_HOST, "127.0.0.1");
        profile.setParameter(Profile.LOCAL_PORT, System.getProperty("warehouse.port", "1108"));
        profile.setParameter(Profile.NO_MTP, "true");
        AgentContainer container = Runtime.instance().createMainContainer(profile);
        if (container == null) {
            throw new IllegalStateException("Не удалось запустить контейнер JADE");
        }
        try {
            Map<Category, String> directory = new EnumMap<>(Category.class);
            for (var entry : SUPPLIERS.entrySet()) {
                String supplier = entry.getKey();
                Category[] categories = entry.getValue().toArray(Category[]::new);
                for (Category category : categories) {
                    directory.put(category, supplier);
                }
                container.createNewAgent(supplier, SupplierAgent.class.getName(),
                        new Object[]{categories}).start();
            }
            container.createNewAgent(SupplyAgent.PROCUREMENT, ProcurementAgent.class.getName(),
                    new Object[]{Map.copyOf(directory)}).start();

            var finished = new CompletableFuture<Void>();
            container.createNewAgent("warehouse-manager", WarehouseManagerAgent.class.getName(),
                    new Object[]{seed, rounds, finished}).start();
            finished.get(120, TimeUnit.SECONDS);
        } finally {
            container.kill();
        }
    }
}
