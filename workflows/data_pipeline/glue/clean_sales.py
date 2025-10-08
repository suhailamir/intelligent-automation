import sys
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

args = getResolvedOptions(sys.argv, ["JOB_NAME", "raw_bucket", "curated_bucket"])

sc = SparkContext()
sc.setLogLevel("WARN")
glue_context = GlueContext(sc)
spark = glue_context.spark_session
job = Job(glue_context)
job.init(args["JOB_NAME"], args)

raw_path = f"s3://{args['raw_bucket']}/sales/raw/"
curated_path = f"s3://{args['curated_bucket']}/sales/curated/"

df = spark.read.option("header", True).csv(raw_path)

canonical = (
    df.selectExpr(
        "cast(order_id as string) order_id",
        "to_timestamp(order_date) order_date",
        "cast(sku as string) sku",
        "cast(units_sold as int) units_sold",
        "cast(unit_price as double) unit_price",
        "coalesce(cast(discount as double), 0.0) discount",
        "coalesce(cast(promo_flag as boolean), false) promo_flag",
        "cast(channel as string) channel",
        "cast(region as string) region",
        "cast(inventory_level as int) inventory_level"
    )
)

canonical = canonical.withColumn("revenue", canonical.units_sold * (canonical.unit_price - canonical.discount))

canonical.write.mode("overwrite").partitionBy("region", "channel").parquet(curated_path)

job.commit()
