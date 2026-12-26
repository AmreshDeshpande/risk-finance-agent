import duckdb
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

# 1. Initialize Local SparkSession (Replaces AWS GlueContext locally)
spark = SparkSession.builder \
    .appName("RiskFinanceDataHubETL") \
    .master("local[*]") \
    .getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

# 2. Read Bronze Data
wires_df = spark.read.option("header", "true").csv("data/bronze/wire_transfers.csv")
kyc_df = spark.read.option("header", "true").csv("data/bronze/kyc_entities.csv")

# 3. Feature Engineering: 24-hour rolling volume & Smurfing detection
wires_clean = wires_df.withColumn("amount", F.col("amount").cast("double")) \
                      .withColumn("tx_ts", F.to_timestamp("timestamp"))

window_24h = Window.partitionBy("sender_account_id") \
                   .orderBy(F.col("tx_ts").cast("long")) \
                   .rangeBetween(-86400, 0)

gold_df = wires_clean.withColumn("rolling_24h_vol", F.sum("amount").over(window_24h)) \
    .withColumn("tx_count_24h", F.count("tx_id").over(window_24h)) \
    .withColumn(
        "smurfing_flag",
        F.when((F.col("rolling_24h_vol") > 10000) & (F.col("amount") < 10000), True).otherwise(False)
    ) \
    .join(kyc_df, wires_clean.sender_account_id == kyc_df.account_id, "left") \
    .drop("account_id")

# 4. Write Gold Parquet & Load into DuckDB (Simulating AWS Redshift)
gold_parquet_path = "data/gold/fact_wire_risk.parquet"
gold_df.write.mode("overwrite").parquet(gold_parquet_path)

con = duckdb.connect("data/gold/risk_hub.duckdb")
con.execute("CREATE SCHEMA IF NOT EXISTS gold;")
con.execute(f"CREATE OR REPLACE TABLE gold.fact_wire_risk AS SELECT * FROM read_parquet('{gold_parquet_path}/*.parquet');")

print("Gold Layer Loaded into DuckDB. Sample flagged rows:")
print(con.execute("SELECT sender_account_id, legal_name, rolling_24h_vol, tx_count_24h, smurfing_flag FROM gold.fact_wire_risk WHERE smurfing_flag = True").fetchall())
con.close()
spark.stop()
