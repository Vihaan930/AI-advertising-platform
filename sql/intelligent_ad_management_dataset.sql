-- Intelligent Advertising Management sample dataset
-- Target: MySQL 8.0+
-- All businesses, account IDs, and performance figures are fictional.

CREATE DATABASE IF NOT EXISTS intelligent_ad_management;
USE intelligent_ad_management;

DROP TABLE IF EXISTS tool_invocation_logs;
DROP TABLE IF EXISTS voice_requests;
DROP TABLE IF EXISTS daily_campaign_metrics;
DROP TABLE IF EXISTS campaigns;
DROP TABLE IF EXISTS ad_accounts;
DROP TABLE IF EXISTS clients;

CREATE TABLE clients (
  client_id INT PRIMARY KEY AUTO_INCREMENT,
  business_name VARCHAR(120) NOT NULL,
  contact_name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  phone VARCHAR(30),
  industry VARCHAR(80) NOT NULL,
  preferred_language VARCHAR(10) NOT NULL DEFAULT 'en',
  city VARCHAR(80),
  country VARCHAR(80) NOT NULL DEFAULT 'India',
  status ENUM('active', 'inactive') NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL
);

CREATE TABLE ad_accounts (
  ad_account_id INT PRIMARY KEY AUTO_INCREMENT,
  client_id INT NOT NULL,
  platform ENUM('google_ads', 'meta_ads') NOT NULL,
  external_account_id VARCHAR(80) NOT NULL,
  currency_code CHAR(3) NOT NULL DEFAULT 'INR',
  account_status ENUM('active', 'paused', 'disconnected') NOT NULL DEFAULT 'active',
  connected_at DATETIME NOT NULL,
  UNIQUE KEY uq_platform_account (platform, external_account_id),
  CONSTRAINT fk_ad_accounts_client FOREIGN KEY (client_id) REFERENCES clients(client_id)
);

CREATE TABLE campaigns (
  campaign_id INT PRIMARY KEY AUTO_INCREMENT,
  ad_account_id INT NOT NULL,
  external_campaign_id VARCHAR(80) NOT NULL,
  campaign_name VARCHAR(160) NOT NULL,
  objective ENUM('awareness', 'traffic', 'leads', 'sales', 'app_promotion') NOT NULL,
  channel_type VARCHAR(40) NOT NULL,
  targeting_summary VARCHAR(500),
  daily_budget DECIMAL(12,2) NOT NULL,
  start_date DATE NOT NULL,
  end_date DATE NULL,
  status ENUM('draft', 'active', 'paused', 'completed') NOT NULL,
  created_via ENUM('dashboard', 'agent', 'voice_agent') NOT NULL DEFAULT 'agent',
  created_at DATETIME NOT NULL,
  UNIQUE KEY uq_account_campaign (ad_account_id, external_campaign_id),
  CONSTRAINT fk_campaigns_account FOREIGN KEY (ad_account_id) REFERENCES ad_accounts(ad_account_id)
);

CREATE TABLE daily_campaign_metrics (
  metric_id BIGINT PRIMARY KEY AUTO_INCREMENT,
  campaign_id INT NOT NULL,
  metric_date DATE NOT NULL,
  impressions INT UNSIGNED NOT NULL DEFAULT 0,
  clicks INT UNSIGNED NOT NULL DEFAULT 0,
  spend DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  conversions DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  conversion_value DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  UNIQUE KEY uq_campaign_metric_date (campaign_id, metric_date),
  CONSTRAINT fk_metrics_campaign FOREIGN KEY (campaign_id) REFERENCES campaigns(campaign_id)
);

CREATE TABLE voice_requests (
  request_id BIGINT PRIMARY KEY AUTO_INCREMENT,
  client_id INT NOT NULL,
  transcript TEXT NOT NULL,
  detected_language VARCHAR(10) NOT NULL,
  input_mode ENUM('voice', 'text') NOT NULL,
  intent VARCHAR(80) NOT NULL,
  transcription_confidence DECIMAL(4,3),
  request_status ENUM('completed', 'needs_confirmation', 'failed') NOT NULL,
  requested_at DATETIME NOT NULL,
  CONSTRAINT fk_voice_requests_client FOREIGN KEY (client_id) REFERENCES clients(client_id)
);

CREATE TABLE tool_invocation_logs (
  invocation_id BIGINT PRIMARY KEY AUTO_INCREMENT,
  request_id BIGINT NULL,
  tool_name VARCHAR(100) NOT NULL,
  action_name VARCHAR(100) NOT NULL,
  input_payload JSON NOT NULL,
  result_status ENUM('success', 'failed', 'pending') NOT NULL,
  executed_at DATETIME NOT NULL,
  CONSTRAINT fk_invocations_request FOREIGN KEY (request_id) REFERENCES voice_requests(request_id)
);

INSERT INTO clients
  (client_id, business_name, contact_name, email, phone, industry, preferred_language, city, country, status, created_at)
VALUES
  (1, 'GreenLeaf Organics', 'Ananya Sharma', 'ananya@greenleaf.example', '+91-98765-10001', 'Organic grocery', 'en', 'Bengaluru', 'India', 'active', '2026-01-08 10:15:00'),
  (2, 'Swaad Home Kitchen', 'Rohit Verma', 'rohit@swaad.example', '+91-98765-10002', 'Food delivery', 'hi', 'Delhi', 'India', 'active', '2026-01-12 14:30:00'),
  (3, 'Aarohan Fitness Studio', 'Mitali Das', 'mitali@aarohan.example', '+91-98765-10003', 'Fitness', 'bn', 'Kolkata', 'India', 'active', '2026-02-02 09:00:00'),
  (4, 'Nila Handlooms', 'Kavya Menon', 'kavya@nilahandlooms.example', '+91-98765-10004', 'Apparel', 'ml', 'Kochi', 'India', 'active', '2026-02-18 11:45:00'),
  (5, 'Coastal Stay Homes', 'Arjun Naik', 'arjun@coastalstay.example', '+91-98765-10005', 'Hospitality', 'en', 'Goa', 'India', 'inactive', '2026-03-01 16:20:00');

INSERT INTO ad_accounts
  (ad_account_id, client_id, platform, external_account_id, currency_code, account_status, connected_at)
VALUES
  (1, 1, 'google_ads', 'GL-ADS-1001', 'INR', 'active', '2026-01-09 09:00:00'),
  (2, 1, 'meta_ads', 'act_9001001', 'INR', 'active', '2026-01-10 09:00:00'),
  (3, 2, 'google_ads', 'SHK-ADS-1002', 'INR', 'active', '2026-01-13 11:00:00'),
  (4, 3, 'meta_ads', 'act_9001003', 'INR', 'active', '2026-02-03 10:20:00'),
  (5, 4, 'google_ads', 'NH-ADS-1004', 'INR', 'active', '2026-02-19 12:00:00'),
  (6, 5, 'meta_ads', 'act_9001005', 'INR', 'paused', '2026-03-02 10:00:00');

INSERT INTO campaigns
  (campaign_id, ad_account_id, external_campaign_id, campaign_name, objective, channel_type, targeting_summary, daily_budget, start_date, end_date, status, created_via, created_at)
VALUES
  (1, 1, 'G-GL-001', 'Bengaluru Organic Delivery', 'sales', 'search', 'Organic grocery shoppers within 12 km of Indiranagar', 1800.00, '2026-08-20', NULL, 'active', 'agent', '2026-08-19 17:10:00'),
  (2, 2, 'M-GL-002', 'Monsoon Produce Reels', 'awareness', 'instagram_reels', 'Adults 23-45 in Bengaluru interested in healthy eating', 1200.00, '2026-09-01', '2026-09-30', 'active', 'voice_agent', '2026-08-30 12:15:00'),
  (3, 3, 'G-SHK-001', 'Lunch Delivery Near Me', 'leads', 'search', 'Hindi and English lunch-delivery searches in South Delhi', 1500.00, '2026-08-25', NULL, 'active', 'voice_agent', '2026-08-24 18:40:00'),
  (4, 4, 'M-AFS-001', 'Durga Puja Fitness Trial', 'leads', 'facebook_instagram', 'Adults 20-40 within 8 km of Salt Lake interested in fitness', 1000.00, '2026-09-03', '2026-09-28', 'active', 'agent', '2026-09-02 09:30:00'),
  (5, 5, 'G-NH-001', 'Onam Handloom Collection', 'sales', 'shopping', 'India shoppers searching for Kerala handloom sarees', 2200.00, '2026-08-15', '2026-09-20', 'active', 'dashboard', '2026-08-14 13:20:00'),
  (6, 5, 'G-NH-002', 'Festive Saree Discovery', 'traffic', 'display', 'Women 25-50 in Kerala and Tamil Nadu interested in ethnic fashion', 900.00, '2026-08-18', NULL, 'paused', 'agent', '2026-08-17 16:00:00'),
  (7, 6, 'M-CSH-001', 'Goa Weekend Escapes', 'leads', 'facebook_instagram', 'Mumbai and Pune travelers interested in short stays', 2500.00, '2026-07-15', '2026-08-31', 'completed', 'dashboard', '2026-07-14 15:30:00');

INSERT INTO daily_campaign_metrics
  (campaign_id, metric_date, impressions, clicks, spend, conversions, conversion_value)
VALUES
  (1, '2026-09-10', 12450, 542, 1715.30, 38.00, 9120.00),
  (1, '2026-09-11', 13120, 575, 1788.60, 41.00, 9840.00),
  (2, '2026-09-10', 28900, 706, 1134.20, 12.00, 2760.00),
  (2, '2026-09-11', 30110, 744, 1189.80, 14.00, 3220.00),
  (3, '2026-09-10', 9820, 634, 1462.50, 54.00, 8100.00),
  (3, '2026-09-11', 10540, 671, 1494.10, 57.00, 8550.00),
  (4, '2026-09-10', 18400, 518, 940.00, 31.00, 4650.00),
  (4, '2026-09-11', 19650, 556, 976.40, 34.00, 5100.00),
  (5, '2026-09-10', 15980, 821, 2132.70, 47.00, 14100.00),
  (5, '2026-09-11', 16420, 846, 2189.90, 51.00, 15300.00),
  (6, '2026-09-10', 0, 0, 0.00, 0.00, 0.00),
  (6, '2026-09-11', 0, 0, 0.00, 0.00, 0.00),
  (7, '2026-08-30', 22100, 690, 2410.50, 29.00, 20300.00),
  (7, '2026-08-31', 23750, 725, 2498.00, 33.00, 23100.00);

INSERT INTO voice_requests
  (request_id, client_id, transcript, detected_language, input_mode, intent, transcription_confidence, request_status, requested_at)
VALUES
  (1, 2, 'Mere lunch campaign ka budget 1500 rupaye roz rakho', 'hi', 'voice', 'update_campaign_budget', 0.964, 'completed', '2026-08-24 18:38:00'),
  (2, 1, 'Create an Instagram campaign for monsoon vegetables in Bengaluru', 'en', 'voice', 'create_campaign', 0.982, 'completed', '2026-08-30 12:10:00'),
  (3, 3, 'সল্ট লেকের কাছে ফ্রি ট্রায়াল ক্লাসের বিজ্ঞাপন চালু করো', 'bn', 'voice', 'create_campaign', 0.941, 'completed', '2026-09-02 09:25:00'),
  (4, 4, 'എന്റെ ഫെസ്റ്റീവ് സാരി ക്യാമ്പയിന്റെ പ്രകടനം കാണിക്കൂ', 'ml', 'voice', 'get_campaign_performance', 0.933, 'completed', '2026-09-11 18:05:00'),
  (5, 5, 'Pause the Goa weekend campaign', 'en', 'text', 'pause_campaign', 1.000, 'completed', '2026-08-31 20:00:00');

INSERT INTO tool_invocation_logs
  (invocation_id, request_id, tool_name, action_name, input_payload, result_status, executed_at)
VALUES
  (1, 1, 'campaign_tool', 'update_budget', JSON_OBJECT('campaign_id', 3, 'daily_budget', 1500.00, 'currency', 'INR'), 'success', '2026-08-24 18:40:00'),
  (2, 2, 'campaign_tool', 'create_campaign', JSON_OBJECT('campaign_id', 2, 'platform', 'meta_ads', 'objective', 'awareness'), 'success', '2026-08-30 12:15:00'),
  (3, 3, 'campaign_tool', 'create_campaign', JSON_OBJECT('campaign_id', 4, 'platform', 'meta_ads', 'objective', 'leads'), 'success', '2026-09-02 09:30:00'),
  (4, 4, 'analytics_tool', 'get_campaign_performance', JSON_OBJECT('campaign_id', 5, 'date_from', '2026-09-10', 'date_to', '2026-09-11'), 'success', '2026-09-11 18:05:02'),
  (5, 5, 'campaign_tool', 'pause_campaign', JSON_OBJECT('campaign_id', 7), 'success', '2026-08-31 20:00:03');

-- Example report: daily return on ad spend (ROAS) for active campaigns.
SELECT c.campaign_name, m.metric_date, m.spend, m.conversions, m.conversion_value,
       ROUND(m.conversion_value / NULLIF(m.spend, 0), 2) AS roas
FROM campaigns AS c
JOIN daily_campaign_metrics AS m ON m.campaign_id = c.campaign_id
WHERE c.status = 'active'
ORDER BY m.metric_date DESC, c.campaign_name;
