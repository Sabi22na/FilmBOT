import pandas as pd
from scipy.stats import pearsonr

# Загрузка данных
df = pd.read_csv('imdb_top_1000.csv')

# Преобразование рейтинга в числовой тип
df['IMDB_Rating'] = pd.to_numeric(df['IMDB_Rating'], errors='coerce')
df = df.dropna(subset=['Series_Title', 'IMDB_Rating'])

# Очистка данных от пропусков в 'No_of_Votes'
df_clean = df.dropna(subset=['No_of_Votes'])

# Преобразование 'No_of_Votes' в числовой тип (удаляем запятые)
df_clean['No_of_Votes'] = pd.to_numeric(
    df_clean['No_of_Votes'].astype(str).str.replace(',', ''),
    errors='coerce'
)

# Удаляем строки, где 'No_of_Votes' стал NaN после преобразования
df_clean = df_clean.dropna(subset=['No_of_Votes'])

# Расчёт коэффициента корреляции Пирсона
corr, p_value = pearsonr(df_clean['IMDB_Rating'], df_clean['No_of_Votes'])

print(f"Коэффициент корреляции: {corr:.3f}")
print(f"p-value: {p_value:.3e}")

if p_value < 0.05:
    print("Гипотеза подтверждена: Корреляция статистически значима.")
else:
    print("Гипотеза отвергнута: Корреляция не значима.")