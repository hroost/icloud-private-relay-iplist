CREATE OR REPLACE FUNCTION `my-project.network.is_icloud_relay`(client_ip STRING)
RETURNS BOOL AS (
  EXISTS (
    SELECT 1
    FROM `my-project.network.icloud_relay_current` AS r
    WHERE IF(
      BYTE_LENGTH(NET.SAFE_IP_FROM_STRING(client_ip)) = IF(r.ip_version = 4, 4, 16),
      NET.IP_TRUNC(NET.SAFE_IP_FROM_STRING(client_ip), r.prefix_length)
        = NET.IP_FROM_STRING(r.network_address),
      FALSE
    )
  )
);
