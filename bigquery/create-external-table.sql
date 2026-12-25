CREATE OR REPLACE EXTERNAL TABLE `my-project.network.icloud_relay_current_external`
OPTIONS (format = 'PARQUET', uris = ['gs://my-bucket/relay/ip-ranges.parquet']);

CREATE OR REPLACE EXTERNAL TABLE `my-project.network.icloud_relay_geo_external`
OPTIONS (format = 'PARQUET', uris = ['gs://my-bucket/relay/geo/ip-ranges.parquet']);
