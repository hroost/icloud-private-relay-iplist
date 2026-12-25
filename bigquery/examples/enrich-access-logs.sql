-- Filter logs to the desired partitions before expanding distinct IPs.
WITH logs AS (
  SELECT * FROM `my-project.logs.access_logs`
  WHERE DATE(timestamp) = @log_date
), clients AS (
  SELECT DISTINCT NET.SAFE_IP_FROM_STRING(client_ip) AS addr FROM logs
), ranges AS (
  SELECT IF(ip_version = 4, 4, 16) AS width, prefix_length,
         NET.IP_FROM_STRING(network_address) AS network
  FROM `my-project.network.icloud_relay_current`
), prefixes AS (
  SELECT DISTINCT width, prefix_length FROM ranges
), candidates AS (
  SELECT addr, prefix_length,
         IF(BYTE_LENGTH(addr) = width, NET.IP_TRUNC(addr, prefix_length), NULL) AS network
  FROM clients JOIN prefixes ON BYTE_LENGTH(addr) = width
), matched AS (
  SELECT DISTINCT addr FROM candidates JOIN ranges USING (network, prefix_length)
)
SELECT l.*, m.addr IS NOT NULL AS is_icloud_private_relay
FROM logs AS l LEFT JOIN matched AS m ON NET.SAFE_IP_FROM_STRING(l.client_ip) = m.addr;
