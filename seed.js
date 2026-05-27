// Seed script for MongoMind demo database
use mongomind_demo;

// Users collection
db.users.insertMany([
  {name: "Alice Chen", email: "alice@example.com", role: "admin", country: "US", signupDate: new Date("2025-01-15"), orders: 47, revenue: 12450.00, tags: ["enterprise", "beta"]},
  {name: "Bob Martinez", email: "bob@example.com", role: "user", country: "MX", signupDate: new Date("2025-03-22"), orders: 12, revenue: 1830.50, tags: ["mobile"]},
  {name: "Clara Nguyen", email: "clara@example.com", role: "user", country: "VN", signupDate: new Date("2025-02-10"), orders: 89, revenue: 32100.75, tags: ["enterprise", "api"]},
  {name: "David Kim", email: "david@example.com", role: "editor", country: "KR", signupDate: new Date("2025-05-01"), orders: 3, revenue: 450.00, tags: []},
  {name: "Eva Johansson", email: "eva@example.com", role: "user", country: "SE", signupDate: new Date("2025-01-28"), orders: 156, revenue: 67890.00, tags: ["enterprise", "api", "beta"]},
  {name: "Frank Okafor", email: "frank@example.com", role: "user", country: "NG", signupDate: new Date("2025-04-15"), orders: 28, revenue: 5200.00, tags: ["mobile"]},
  {name: "Grace Liu", email: "grace@example.com", role: "admin", country: "CN", signupDate: new Date("2024-11-01"), orders: 234, revenue: 98500.00, tags: ["enterprise", "api", "beta", "priority"]},
  {name: "Hiro Tanaka", email: "hiro@example.com", role: "editor", country: "JP", signupDate: new Date("2025-06-01"), orders: 1, revenue: 150.00, tags: []},
]);

// Products collection
db.products.insertMany([
  {sku: "LAP-001", name: "ProBook X1", category: "Laptops", price: 1299.99, stock: 45, rating: 4.5},
  {sku: "LAP-002", name: "ProBook X2", category: "Laptops", price: 1899.99, stock: 12, rating: 4.7},
  {sku: "MON-001", name: "UltraView 27", category: "Monitors", price: 449.99, stock: 78, rating: 4.2},
  {sku: "MON-002", name: "UltraView 32", category: "Monitors", price: 699.99, stock: 23, rating: 4.6},
  {sku: "KEY-001", name: "MechBoard Pro", category: "Keyboards", price: 149.99, stock: 200, rating: 4.8},
  {sku: "KEY-002", name: "SlimType", category: "Keyboards", price: 79.99, stock: 150, rating: 4.0},
  {sku: "MOU-001", name: "SwiftClick", category: "Mice", price: 59.99, stock: 300, rating: 4.3},
  {sku: "HDW-001", name: "DockStation Pro", category: "Accessories", price: 199.99, stock: 5, rating: 4.9},
]);

// Orders collection
db.orders.insertMany([
  {userId: 1, product: "ProBook X1", quantity: 2, total: 2599.98, status: "completed", date: new Date("2025-05-20")},
  {userId: 1, product: "MechBoard Pro", quantity: 1, total: 149.99, status: "completed", date: new Date("2025-05-21")},
  {userId: 3, product: "UltraView 32", quantity: 1, total: 699.99, status: "shipped", date: new Date("2025-06-01")},
  {userId: 5, product: "ProBook X2", quantity: 1, total: 1899.99, status: "pending", date: new Date("2025-06-03")},
  {userId: 7, product: "DockStation Pro", quantity: 3, total: 599.97, status: "completed", date: new Date("2025-05-15")},
  {userId: 3, product: "SwiftClick", quantity: 5, total: 299.95, status: "completed", date: new Date("2025-05-28")},
]);

// Create indexes
db.users.createIndex({email: 1}, {unique: true});
db.users.createIndex({country: 1});
db.users.createIndex({role: 1});
db.users.createIndex({signupDate: -1});
db.products.createIndex({category: 1});
db.products.createIndex({sku: 1}, {unique: true});
db.orders.createIndex({userId: 1});
db.orders.createIndex({status: 1});

print("Users: " + db.users.countDocuments({}));
print("Products: " + db.products.countDocuments({}));
print("Orders: " + db.orders.countDocuments({}));
print("Done!");
