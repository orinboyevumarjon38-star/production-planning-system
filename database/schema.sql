CREATE TABLE users (
  user_id SERIAL PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(100) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(30) NOT NULL
);
CREATE TABLE customers (
  customer_id SERIAL PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  phone VARCHAR(20)
);
CREATE TABLE products (
  product_id SERIAL PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  unit VARCHAR(20),
  production_time_min INT
);
CREATE TABLE materials (
  material_id SERIAL PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  unit VARCHAR(20),
  stock_qty DECIMAL(12,2) DEFAULT 0
);
CREATE TABLE bom_items (
  bom_id SERIAL PRIMARY KEY,
  product_id INT REFERENCES products(product_id),
  material_id INT REFERENCES materials(material_id),
  qty_per_unit DECIMAL(12,3) NOT NULL
);
CREATE TABLE orders (
  order_id SERIAL PRIMARY KEY,
  customer_id INT REFERENCES customers(customer_id),
  due_date DATE NOT NULL,
  status VARCHAR(20) DEFAULT 'yangi'
);
CREATE TABLE order_items (
  item_id SERIAL PRIMARY KEY,
  order_id INT REFERENCES orders(order_id),
  product_id INT REFERENCES products(product_id),
  quantity INT NOT NULL
);
CREATE TABLE machines (
  machine_id SERIAL PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  capacity_per_hour INT,
  status VARCHAR(20) DEFAULT 'bo''sh'
);
CREATE TABLE production_plans (
  plan_id SERIAL PRIMARY KEY,
  order_id INT REFERENCES orders(order_id),
  machine_id INT REFERENCES machines(machine_id),
  start_time TIMESTAMP,
  end_time TIMESTAMP,
  status VARCHAR(20) DEFAULT 'rejalashtirilgan'
);
CREATE TABLE work_logs (
  log_id SERIAL PRIMARY KEY,
  plan_id INT REFERENCES production_plans(plan_id),
  user_id INT REFERENCES users(user_id),
  produced_qty INT,
  defect_qty INT DEFAULT 0,
  created_at TIMESTAMP DEFAULT NOW()
);
