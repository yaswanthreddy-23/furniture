# FurnishFusion — Project Documentation

## 1. Project Overview
**FurnishFusion** is a modern web-based furniture marketplace built with **Python Flask** and **Boto3**, designed for deployment on **Amazon EC2** behind an Elastic Load Balancer with **Amazon DynamoDB** for scalable NoSQL storage, **Amazon SNS** for automated order confirmation notifications, and **AWS IAM** for secure access control.

### Key Features
- **User Authentication**: Registration, login, and session management with hashed passwords (`werkzeug.security`).
- **Product Catalog & Filtering**: Browse furniture collections with search, category, and max-price filters.
- **Product Details**: View material, dimensions, stock, and add quantities to cart.
- **Cart & Checkout**: Update item quantities, remove items, and place orders with automated **Amazon SNS** notifications.
- **Order History**: View past orders and shipping details.
- **Admin Collection Management**: Add or remove furniture items from the catalog.
- **Dual Mode**: Runs out-of-the-box in **Local Demo Mode** (`USE_AWS=false`) and switches seamlessly to **AWS Live Mode** (`USE_AWS=true`).

---

## 2. Folder Structure
```text
FurnishFusion/
├── app.py                  # Flask backend & Boto3 AWS integration (DynamoDB, SNS)
├── requirements.txt        # Python dependencies
├── DOCUMENTATION.md        # Complete project & AWS setup guide
└── templates/              # All HTML templates (CSS & JS embedded inline)
    ├── base.html
    ├── index.html
    ├── product.html
    ├── cart.html
    ├── login.html
    ├── register.html
    ├── orders.html
    └── admin.html
```
> Note: All CSS and JavaScript are embedded directly inside the `templates/` HTML files; there is no separate `static/` folder.

---

## 3. DynamoDB Database Design

FurnishFusion uses **3 Amazon DynamoDB tables**:

| Table Name | Partition Key (Type) | Purpose | Key Attributes |
| :--- | :--- | :--- | :--- |
| `FurnishFusion_Users` | `email` (String) | Stores registered customer and admin accounts | `user_id`, `email`, `name`, `password_hash`, `role`, `created_at` |
| `FurnishFusion_Products` | `product_id` (String) | Stores furniture catalog items | `product_id`, `name`, `category`, `price`, `material`, `dimensions`, `stock`, `image_url`, `description` |
| `FurnishFusion_Orders` | `order_id` (String) | Stores customer orders and line items | `order_id`, `user_email`, `customer_name`, `shipping_address`, `items`, `total_amount`, `status`, `created_at` |

---

## 4. Manual AWS Console Setup Instructions

### A. Create DynamoDB Tables
1. Open the **AWS Management Console** and navigate to **DynamoDB**.
2. Click **Create table** for each of the following:
   - **Table 1**:
     - Table name: `FurnishFusion_Users`
     - Partition key: `email` (Type: `String`)
     - Table settings: Default settings (On-demand capacity recommended) -> Click **Create table**.
   - **Table 2**:
     - Table name: `FurnishFusion_Products`
     - Partition key: `product_id` (Type: `String`)
     - Table settings: Default settings -> Click **Create table**.
   - **Table 3**:
     - Table name: `FurnishFusion_Orders`
     - Partition key: `order_id` (Type: `String`)
     - Table settings: Default settings -> Click **Create table**.

### B. Create Amazon SNS Topic (Order Notifications)
1. Navigate to **Amazon SNS** in the AWS Console.
2. Click **Topics** -> **Create topic**.
3. Select **Standard**, name it `FurnishFusion-Order-Notifications`, and click **Create topic**.
4. Copy the **Topic ARN** (e.g., `arn:aws:sns:us-east-1:123456789012:FurnishFusion-Order-Notifications`).
5. Click **Create subscription**:
   - Protocol: `Email`
   - Endpoint: Your email address
   - Confirm the subscription from your email inbox.

### C. Configure AWS IAM Role for EC2
1. Navigate to **IAM** -> **Roles** -> **Create role**.
2. Select **AWS service** -> **EC2** -> **Next**.
3. Attach policies:
   - `AmazonDynamoDBFullAccess` (or a least-privilege policy scoped to the 3 `FurnishFusion_*` tables)
   - `AmazonSNSFullAccess` (or scoped to `sns:Publish` on your Topic ARN)
4. Name the role `FurnishFusion-EC2-Role` and click **Create role**.

### D. Deploy on Amazon EC2
1. Launch an **Amazon Linux 2023** or **Ubuntu 22.04** EC2 instance.
2. Under **Advanced details** -> **IAM instance profile**, attach `FurnishFusion-EC2-Role`.
3. Configure **Security Group** to allow inbound HTTP (port `80` or `5000`) and SSH (port `22`).
4. SSH into the instance and run:
   ```bash
   sudo apt update && sudo apt install -y python3-pip
   pip3 install -r requirements.txt
   export USE_AWS=true
   export AWS_REGION=us-east-1
   export SNS_TOPIC_ARN="arn:aws:sns:us-east-1:123456789012:FurnishFusion-Order-Notifications"
   python3 app.py
   ```
5. Point your **Elastic Load Balancer (ELB)** health check to `/health` (returns HTTP `200`).

---

## 5. Running Locally (Demo Mode)
```bash
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000` in your browser.
- **Demo Admin Login**: `admin@furnishfusion.com` / `admin123`
