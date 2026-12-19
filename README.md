# FurnishFusion — Modern Furniture Marketplace

FurnishFusion is a modern web-based furniture marketplace built with **Python Flask** and **AWS** services. It provides user authentication, product catalog browsing with category/price/keyword filtering, shopping cart management, catalog administration, and automated order confirmation notifications.

---

## 1. Architecture Overview

- **Backend**: Python Flask (`app.py`) using `boto3` for AWS integration.
- **Frontend**: Responsive HTML5 templates with embedded CSS and JavaScript inside `templates/` (no separate `static/` folder).
- **Database**: **Amazon DynamoDB** for scalable NoSQL storage of users, products, and orders.
- **Notifications**: **Amazon SNS** for publishing order confirmation alerts.
- **Compute & Scaling**: **Amazon EC2** instances in an **Auto Scaling Group (ASG)** behind an **Elastic Load Balancer (ELB)** using the `/health` endpoint.
- **Security**: **AWS IAM** instance role attached to EC2 for credential-free access to DynamoDB and SNS.

---

## 2. Folder Structure

```text
FurnishFusion/
├── app.py                  # Flask backend & Boto3 AWS integration
├── requirements.txt        # Python dependencies
├── README.md               # Complete project documentation
└── templates/              # All HTML, CSS, and JS files
    ├── index.html          # Storefront & product filtering
    ├── login.html          # User sign-in & registration
    ├── cart.html           # Shopping cart & checkout
    ├── orders.html         # Customer order history
    └── admin.html          # Furniture catalog management
```

---

## 3. DynamoDB Database Design

FurnishFusion uses three dedicated Amazon DynamoDB tables:

| Table Name | Partition Key | Type | Purpose |
| :--- | :--- | :--- | :--- |
| `FurnishFusion_Users` | `email` | String (`S`) | Stores registered user profiles and hashed passwords |
| `FurnishFusion_Products` | `product_id` | String (`S`) | Stores furniture catalog items, pricing, stock, and metadata |
| `FurnishFusion_Orders` | `order_id` | String (`S`) | Stores customer orders, line items, totals, and shipping info |

### Manual Creation Instructions (AWS Console)

1. Sign in to the **AWS Management Console** and open **Amazon DynamoDB**.
2. Select your target region (default: `us-east-1`).
3. Click **Create table** and repeat for each table below:
   - **Table 1**:
     - Table name: `FurnishFusion_Users`
     - Partition key: `email` (String)
     - Capacity mode: **On-demand** (recommended for beginners)
   - **Table 2**:
     - Table name: `FurnishFusion_Products`
     - Partition key: `product_id` (String)
     - Capacity mode: **On-demand**
   - **Table 3**:
     - Table name: `FurnishFusion_Orders`
     - Partition key: `order_id` (String)
     - Capacity mode: **On-demand**
4. Wait until all three tables show **Active** status.

---

## 4. Amazon SNS Setup

1. Open **Amazon SNS** in the AWS Console.
2. Go to **Topics** → **Create topic**.
3. Choose **Standard**, name it `FurnishFusion-Orders`, and click **Create topic**.
4. Copy the **Topic ARN** (e.g., `arn:aws:sns:us-east-1:123456789012:FurnishFusion-Orders`).
5. Click **Create subscription**, select **Email** as the protocol, enter your email address, and confirm the subscription from your inbox.

---

## 5. AWS IAM Role Configuration

Attach an IAM Role to your EC2 instances with the following least-privilege permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:DeleteItem",
        "dynamodb:Scan",
        "dynamodb:Query"
      ],
      "Resource": [
        "arn:aws:dynamodb:*:*:table/FurnishFusion_Users",
        "arn:aws:dynamodb:*:*:table/FurnishFusion_Products",
        "arn:aws:dynamodb:*:*:table/FurnishFusion_Orders"
      ]
    },
    {
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": "arn:aws:sns:*:*:FurnishFusion-Orders"
    }
  ]
}
```

---

## 6. Amazon EC2, ELB & Auto Scaling Deployment

1. **Launch EC2 Instance**:
   - AMI: Amazon Linux 2023 or Ubuntu 22.04.
   - Attach the IAM Role created above.
   - Security Group: Allow inbound HTTP (80) or TCP (5000) from the Load Balancer.
2. **Install & Run**:
   ```bash
   sudo yum update -y
   sudo yum install -y python3 python3-pip git
   pip3 install -r requirements.txt
   export AWS_REGION=us-east-1
   export SNS_TOPIC_ARN=arn:aws:sns:us-east-1:YOUR_ACCOUNT_ID:FurnishFusion-Orders
   export FLASK_SECRET_KEY=your-production-secret
   python3 app.py
   ```
3. **Elastic Load Balancer & Auto Scaling Group**:
   - Create an **Application Load Balancer** forwarding port `80` to a Target Group on port `5000`.
   - Set the Target Group health check path to `/health`.
   - Create a Launch Template from your configured EC2 instance and attach it to an **Auto Scaling Group** linked to the Target Group.

---

## 7. Running Locally

```bash
cd FurnishFusion
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser. If AWS credentials are not configured locally, the storefront automatically falls back to a built-in demo furniture catalog.
