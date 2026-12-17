import csv
with open ("/Users/paula/Lexibank/chaconbaniwa/cldf/languages.csv", encoding="utf-8") as infile:
    doculects="|".join(row[1] for row in csv.reader(infile))
print(doculects)