-- Flat campaign-performance dataset modelled on Social_Media_Advertising.csv.
-- Target: MySQL 8.0+. All values are fictional and currency amounts are INR.

CREATE DATABASE IF NOT EXISTS intelligent_ad_management;
USE intelligent_ad_management;

DROP TABLE IF EXISTS social_style_campaigns;

CREATE TABLE social_style_campaigns (
  campaign_id INT PRIMARY KEY,
  target_audience VARCHAR(40) NOT NULL,
  campaign_goal VARCHAR(40) NOT NULL,
  duration VARCHAR(20) NOT NULL,
  channel_used VARCHAR(30) NOT NULL,
  conversion_rate DECIMAL(5,3) NOT NULL,
  acquisition_cost DECIMAL(12,2) NOT NULL,
  roi DECIMAL(6,2) NOT NULL,
  location VARCHAR(80) NOT NULL,
  language VARCHAR(30) NOT NULL,
  clicks INT UNSIGNED NOT NULL,
  impressions INT UNSIGNED NOT NULL,
  engagement_score TINYINT UNSIGNED NOT NULL,
  customer_segment VARCHAR(60) NOT NULL,
  campaign_date DATE NOT NULL,
  company VARCHAR(120) NOT NULL
);

INSERT INTO social_style_campaigns
  (campaign_id, target_audience, campaign_goal, duration, channel_used, conversion_rate, acquisition_cost, roi, location, language, clicks, impressions, engagement_score, customer_segment, campaign_date, company)
VALUES
  (810001, 'Women 25-34', 'Increase Sales', '30 Days', 'Instagram', 0.082, 36000.00, 4.62, 'Bengaluru', 'English', 1840, 48200, 8, 'Organic Grocery', '2026-08-15', 'GreenLeaf Organics'),
  (810002, 'Men 25-34', 'Brand Awareness', '30 Days', 'Facebook', 0.041, 24000.00, 2.18, 'Bengaluru', 'Kannada', 1365, 39100, 7, 'Organic Grocery', '2026-08-18', 'GreenLeaf Organics'),
  (810003, 'All Ages', 'Market Expansion', '45 Days', 'Google Search', 0.097, 67500.00, 5.11, 'Delhi', 'Hindi', 3280, 64900, 9, 'Food Delivery', '2026-08-10', 'Swaad Home Kitchen'),
  (810004, 'Women 18-24', 'Product Launch', '15 Days', 'Instagram', 0.064, 18000.00, 3.56, 'Delhi', 'Hindi', 975, 28400, 8, 'Food Delivery', '2026-09-01', 'Swaad Home Kitchen'),
  (810005, 'Men 18-24', 'Increase Sales', '30 Days', 'Google Search', 0.112, 45000.00, 5.84, 'Delhi', 'English', 2640, 51800, 8, 'Food Delivery', '2026-08-25', 'Swaad Home Kitchen'),
  (810006, 'Women 25-34', 'Increase Sales', '30 Days', 'Facebook', 0.073, 30000.00, 4.08, 'Kolkata', 'Bengali', 1515, 44600, 7, 'Fitness', '2026-08-20', 'Aarohan Fitness Studio'),
  (810007, 'All Ages', 'Brand Awareness', '45 Days', 'Instagram', 0.038, 40500.00, 2.47, 'Kolkata', 'Bengali', 2025, 73100, 9, 'Fitness', '2026-09-03', 'Aarohan Fitness Studio'),
  (810008, 'Men 35-44', 'Market Expansion', '30 Days', 'Google Search', 0.089, 52500.00, 4.94, 'Kolkata', 'English', 2390, 49300, 7, 'Fitness', '2026-08-28', 'Aarohan Fitness Studio'),
  (810009, 'Women 35-44', 'Increase Sales', '45 Days', 'Instagram', 0.106, 72000.00, 6.21, 'Kochi', 'Malayalam', 3125, 68800, 10, 'Apparel', '2026-08-12', 'Nila Handlooms'),
  (810010, 'Women 45-60', 'Product Launch', '30 Days', 'Facebook', 0.058, 39000.00, 3.17, 'Kochi', 'Malayalam', 1780, 41300, 7, 'Apparel', '2026-09-01', 'Nila Handlooms'),
  (810011, 'Women 25-34', 'Brand Awareness', '15 Days', 'Pinterest', 0.032, 15000.00, 1.86, 'Kochi', 'English', 840, 25200, 6, 'Apparel', '2026-08-24', 'Nila Handlooms'),
  (810012, 'Men 25-34', 'Increase Sales', '30 Days', 'Google Shopping', 0.119, 66000.00, 6.72, 'Kochi', 'English', 3575, 61400, 9, 'Apparel', '2026-08-15', 'Nila Handlooms'),
  (810013, 'All Ages', 'Market Expansion', '60 Days', 'Facebook', 0.069, 96000.00, 4.35, 'Goa', 'English', 4120, 98400, 8, 'Hospitality', '2026-07-01', 'Coastal Stay Homes'),
  (810014, 'Women 25-34', 'Brand Awareness', '30 Days', 'Instagram', 0.044, 33000.00, 2.73, 'Goa', 'Hindi', 1960, 56800, 8, 'Hospitality', '2026-08-01', 'Coastal Stay Homes'),
  (810015, 'Men 35-44', 'Increase Sales', '15 Days', 'Google Search', 0.101, 28500.00, 5.48, 'Mumbai', 'Marathi', 1650, 32700, 7, 'Hospitality', '2026-08-16', 'Coastal Stay Homes'),
  (810016, 'All Ages', 'Product Launch', '15 Days', 'YouTube', 0.027, 21000.00, 1.54, 'Pune', 'English', 1160, 47600, 6, 'Hospitality', '2026-08-20', 'Coastal Stay Homes');
