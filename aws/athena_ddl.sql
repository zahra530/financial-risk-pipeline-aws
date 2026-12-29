-- Athena table over the curated prefix. Not executed here: this is the AWS
-- counterpart of the SQLite table the local run creates.
CREATE EXTERNAL TABLE IF NOT EXISTS risk.credit_default (
    LIMIT_BAL            double,
    SEX                  int,
    EDUCATION            int,
    MARRIAGE             int,
    AGE                  int,
    PAY_0                int,
    BILL_AMT1            double,
    PAY_AMT1             double,
    defaulted            int,
    exposure             double,
    credit_utilisation   double
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://risk-pipeline/curated/credit_default/'
TBLPROPERTIES ('skip.header.line.count'='1');
