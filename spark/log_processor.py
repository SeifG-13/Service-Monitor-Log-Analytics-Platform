#!/usr/bin/env python3
"""
Spark Streaming Job - Log Processing Pipeline
Reads logs from Kafka, processes them, and writes to Elasticsearch/PostgreSQL
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    from_json, col, window, count, avg, expr,
    current_timestamp, lit, when, udf
)
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType,
    IntegerType, MapType
)

# Define log schema
LOG_SCHEMA = StructType([
    StructField("timestamp", StringType(), True),
    StructField("level", StringType(), True),
    StructField("service", StringType(), True),
    StructField("message", StringType(), True),
    StructField("logger", StringType(), True),
    StructField("endpoint", StringType(), True),
    StructField("method", StringType(), True),
    StructField("status", IntegerType(), True),
    StructField("latency_ms", IntegerType(), True),
    StructField("error_type", StringType(), True),
])

def create_spark_session():
    """Create and configure Spark session"""
    return SparkSession.builder \
        .appName("ServiceMonitorLogProcessor") \
        .config("spark.streaming.stopGracefullyOnShutdown", "true") \
        .config("spark.sql.streaming.checkpointLocation", "/tmp/checkpoint") \
        .config("spark.jars.packages", 
                "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0,"
                "org.elasticsearch:elasticsearch-spark-30_2.12:8.11.0,"
                "org.postgresql:postgresql:42.6.0") \
        .getOrCreate()

def read_from_kafka(spark, kafka_servers, topic):
    """Read streaming data from Kafka"""
    return spark.readStream \
        .format("kafka") \
        .option("kafka.bootstrap.servers", kafka_servers) \
        .option("subscribe", topic) \
        .option("startingOffsets", "latest") \
        .option("failOnDataLoss", "false") \
        .load()

def parse_logs(df):
    """Parse JSON logs from Kafka"""
    return df \
        .selectExpr("CAST(value AS STRING) as json_string") \
        .select(from_json(col("json_string"), LOG_SCHEMA).alias("data")) \
        .select("data.*") \
        .withColumn("processed_at", current_timestamp())

def calculate_metrics(df):
    """Calculate real-time metrics from log stream"""
    
    # Error rate by service (1-minute windows)
    error_rate = df \
        .withWatermark("processed_at", "1 minute") \
        .groupBy(
            window(col("processed_at"), "1 minute"),
            col("service")
        ) \
        .agg(
            count("*").alias("total_logs"),
            count(when(col("level") == "ERROR", 1)).alias("error_count"),
            count(when(col("level") == "WARN", 1)).alias("warn_count"),
            avg("latency_ms").alias("avg_latency_ms")
        ) \
        .withColumn("error_rate", 
                   expr("ROUND(error_count / total_logs * 100, 2)"))
    
    return error_rate

def detect_anomalies(df):
    """Detect anomalies in logs"""
    
    # Flag high error rates (>10%)
    # Flag high latency (>1000ms)
    return df \
        .withColumn("is_anomaly",
            when(
                (col("error_rate") > 10) | 
                (col("avg_latency_ms") > 1000),
                lit(True)
            ).otherwise(lit(False))
        ) \
        .withColumn("anomaly_type",
            when(col("error_rate") > 10, lit("high_error_rate"))
            .when(col("avg_latency_ms") > 1000, lit("high_latency"))
            .otherwise(lit(None))
        )

def write_to_elasticsearch(df, es_host, index_name):
    """Write processed logs to Elasticsearch"""
    return df.writeStream \
        .format("org.elasticsearch.spark.sql") \
        .option("es.nodes", es_host) \
        .option("es.resource", index_name) \
        .option("es.mapping.id", "timestamp") \
        .option("checkpointLocation", f"/tmp/checkpoint/es_{index_name}") \
        .outputMode("append") \
        .start()

def write_to_postgres(df, jdbc_url, table_name, user, password):
    """Write metrics to PostgreSQL"""
    def write_batch(batch_df, batch_id):
        batch_df.write \
            .format("jdbc") \
            .option("url", jdbc_url) \
            .option("dbtable", table_name) \
            .option("user", user) \
            .option("password", password) \
            .option("driver", "org.postgresql.Driver") \
            .mode("append") \
            .save()
    
    return df.writeStream \
        .foreachBatch(write_batch) \
        .option("checkpointLocation", f"/tmp/checkpoint/pg_{table_name}") \
        .outputMode("update") \
        .start()

def write_to_console(df, output_mode="append"):
    """Write to console for debugging"""
    return df.writeStream \
        .format("console") \
        .outputMode(output_mode) \
        .option("truncate", "false") \
        .start()

def main():
    """Main processing pipeline"""
    
    # Configuration
    KAFKA_SERVERS = "kafka:9092"
    KAFKA_TOPIC = "service-logs"
    ES_HOST = "elasticsearch:9200"
    POSTGRES_URL = "jdbc:postgresql://postgres:5432/service_monitor"
    POSTGRES_USER = "monitor"
    POSTGRES_PASSWORD = "monitor_pwd_2024"
    
    print("=" * 60)
    print("Starting Service Monitor Log Processor")
    print("=" * 60)
    
    # Create Spark session
    spark = create_spark_session()
    spark.sparkContext.setLogLevel("WARN")
    
    print(f"Reading from Kafka topic: {KAFKA_TOPIC}")
    
    # Read from Kafka
    raw_stream = read_from_kafka(spark, KAFKA_SERVERS, KAFKA_TOPIC)
    
    # Parse logs
    parsed_logs = parse_logs(raw_stream)
    
    # Calculate metrics
    metrics = calculate_metrics(parsed_logs)
    
    # Detect anomalies
    metrics_with_anomalies = detect_anomalies(metrics)
    
    # Output streams
    queries = []
    
    # Console output for debugging
    console_query = write_to_console(metrics_with_anomalies, "update")
    queries.append(console_query)
    
    # Uncomment to enable Elasticsearch and PostgreSQL outputs:
    # es_query = write_to_elasticsearch(parsed_logs, ES_HOST, "processed-logs")
    # queries.append(es_query)
    
    # pg_query = write_to_postgres(
    #     metrics_with_anomalies,
    #     POSTGRES_URL,
    #     "streaming_metrics",
    #     POSTGRES_USER,
    #     POSTGRES_PASSWORD
    # )
    # queries.append(pg_query)
    
    print("Streaming pipeline started. Waiting for data...")
    
    # Wait for all queries
    for query in queries:
        query.awaitTermination()

if __name__ == "__main__":
    main()
