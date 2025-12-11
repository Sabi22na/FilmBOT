import pandas as pd
import matplotlib.pyplot as plt

# Загрузка данных
df = pd.read_csv('imdb_top_1000.csv')

# Преобразование рейтинга в числовой тип
df['IMDB_Rating'] = pd.to_numeric(df['IMDB_Rating'], errors='coerce')
df = df.dropna(subset=['Series_Title', 'IMDB_Rating'])

# Разделение жанров и подсчёт топ-10
all_genres = df['Genre'].str.split(', ').explode()
top_genres = all_genres.value_counts().head(10)

# Визуализация
top_genres.plot(kind='barh', color='purple')
plt.title('Топ-10 жанров в IMDb Top 1000')
plt.xlabel('Количество фильмов')
plt.gca().invert_yaxis()  # Инвертируем ось Y, чтобы самый частый жанр был сверху
plt.show()