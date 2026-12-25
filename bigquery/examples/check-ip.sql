SELECT ip, `my-project.network.is_icloud_relay`(ip) AS is_icloud_private_relay
FROM UNNEST(['104.28.28.10', '2606:54c0::1', '192.0.2.1', 'invalid']) AS ip;
