import psycopg2
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import os
import sys

# Устанавливаем кодировку вывода для Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

class TechnoEventsAnalyzer:
    def __init__(self):
        try:
            self.connection = psycopg2.connect(
                host="localhost",
                database="techno_events",
                user="postgres",
                password="2005",  # Замените на ваш пароль
                port="5432"
            )
            self.cursor = self.connection.cursor()
            print("[OK] Database connection successful")
        except Exception as e:
            print(f"[ERROR] Database connection error: {e}")
            sys.exit(1)
        
    def execute_query(self, query, params=None):
        """Выполнение SQL запроса и возврат результатов"""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            if query.strip().upper().startswith('SELECT'):
                columns = [desc[0] for desc in self.cursor.description]
                results = self.cursor.fetchall()
                df = pd.DataFrame(results, columns=columns)
                return df
            else:
                self.connection.commit()
                return None
                
        except Exception as e:
            print(f"[ERROR] Error executing query: {e}")
            return None
    
    def basic_queries(self):
        """Базовые проверочные запросы"""
        print("=== BASIC QUERIES ===")
        
        # 1. SELECT * FROM table LIMIT 10
        tables = ['users', 'events', 'artists', 'eventhistory']
        for table in tables:
            print(f"\n--- First 10 rows from {table} ---")
            df = self.execute_query(f"SELECT * FROM {table} LIMIT 10")
            if df is not None and not df.empty:
                print(df)
            else:
                print("No data available")
        
        # 2. Запрос с фильтрацией и сортировкой
        print("\n--- Events in 2024 sorted by date ---")
        df = self.execute_query("""
            SELECT name, date, venue 
            FROM events 
            WHERE date >= '2024-01-01' 
            ORDER BY date DESC
            LIMIT 10
        """)
        if df is not None and not df.empty:
            print(df)
        else:
            print("No events found for 2024")
        
        # 3. Агрегация с GROUP BY
        print("\n--- Event count by genre ---")
        df = self.execute_query("""
            SELECT g.name as genre, COUNT(e.id) as event_count
            FROM events e
            JOIN genres g ON e.genreid = g.id
            GROUP BY g.name
            ORDER BY event_count DESC
        """)
        if df is not None and not df.empty:
            print(df)
        else:
            print("No genre data available")
        
        # 4. JOIN между таблицами
        print("\n--- User event history with details ---")
        df = self.execute_query("""
            SELECT u.username, e.name as event_name, eh.isinterested, eh.hasattended
            FROM eventhistory eh
            JOIN users u ON eh.userid = u.id
            JOIN events e ON eh.eventid = e.id
            LIMIT 10
        """)
        if df is not None and not df.empty:
            print(df)
        else:
            print("No user event history data available")
    
    def analytical_queries(self):
        """Выполнение аналитических запросов"""
        print("\n=== ANALYTICAL QUERIES ===")
        
        # Проверим текущую директорию и файлы
        current_dir = os.getcwd()
        print(f"Current working directory: {current_dir}")
        
        # Проверим, существует ли файл queries.sql
        if not os.path.exists('queries.sql'):
            print("[ERROR] queries.sql file not found in current directory")
            print("Files in current directory:")
            for file in os.listdir('.'):
                print(f"  {file}")
            return
        
        # Чтение запросов из файла
        try:
            with open('queries.sql', 'r', encoding='utf-8') as f:
                content = f.read()
            print("[OK] queries.sql file loaded successfully")
        except Exception as e:
            print(f"[ERROR] Error reading queries.sql: {e}")
            return
        
        # Улучшенное разделение запросов - игнорируем комментарии
        queries = []
        current_query = ""
        
        lines = content.split('\n')
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Пропускаем пустые строки и строки с комментариями
            if not line or line.startswith('--'):
                # Если накопился запрос и встречаем комментарий - сохраняем его
                if current_query and line.startswith('--'):
                    # Проверяем, есть ли точка с запятой в конце текущего запроса
                    if current_query.rstrip().endswith(';'):
                        queries.append(current_query.strip())
                        current_query = ""
                continue
            
            # Добавляем строку к текущему запросу
            current_query += " " + line
            
            # Если строка заканчивается точкой с запятой, завершаем запрос
            if line.endswith(';'):
                queries.append(current_query.strip())
                current_query = ""
        
        # Добавляем последний запрос, если он есть
        if current_query:
            # Добавляем точку с запятой, если её нет
            if not current_query.endswith(';'):
                current_query += ';'
            queries.append(current_query.strip())
        
        # Очищаем запросы от лишних пробелов и пустых строк
        queries = [q for q in queries if q and q.strip() and not q.isspace()]
        
        print(f"Found {len(queries)} queries after processing")
        
        executed_queries = 0
        for i, query in enumerate(queries, 1):
            # Убираем точку с запятой в конце для проверки
            query_check = query.rstrip(';').strip()
            
            # Проверяем, является ли запрос SELECT запросом (игнорируем регистр)
            if not query_check.upper().startswith('SELECT'):
                print(f"Skipping non-SELECT query {i}: {query_check[:50]}...")
                continue
            
            print(f"\n" + "="*60)
            print(f"ANALYTICAL QUERY {i}")
            print("="*60)
            print(f"Query preview: {query[:100]}...")
            
            try:
                df = self.execute_query(query)
                if df is not None:
                    if not df.empty:
                        print(f"[OK] Successfully retrieved {len(df)} rows")
                        print(f"\nFirst 10 rows of results:")
                        print("-" * 50)
                        print(df.head(10))
                        print("-" * 50)
                        
                        # Сохранение результатов в CSV
                        os.makedirs('charts', exist_ok=True)
                        csv_filename = f'charts/query_{i}_results.csv'
                        df.to_csv(csv_filename, index=False, encoding='utf-8')
                        print(f"[OK] Full results saved to {csv_filename}")
                        
                        executed_queries += 1
                    else:
                        print("[INFO] Query returned empty result set")
                else:
                    print("[ERROR] Query execution returned None")
                    
            except Exception as e:
                print(f"[ERROR] Failed to execute query {i}: {e}")
                import traceback
                traceback.print_exc()
        
        print(f"\n[OK] Completed {executed_queries} out of {len(queries)} analytical queries")
    
    def create_charts(self):
        """Создание визуализаций"""
        print("\n=== CREATING CHARTS ===")
        
        # 1. Количество мероприятий по жанрам
        df_genres = self.execute_query("""
            SELECT g.name AS genre, COUNT(e.id) AS event_count
            FROM events e
            JOIN genres g ON e.genreid = g.id
            GROUP BY g.name
            ORDER BY event_count DESC
        """)
        
        if df_genres is not None and not df_genres.empty:
            plt.figure(figsize=(10, 6))
            sns.barplot(data=df_genres, x='event_count', y='genre')
            plt.title('Количество мероприятий по жанрам')
            plt.xlabel('Количество мероприятий')
            plt.ylabel('Жанр')
            plt.tight_layout()
            plt.savefig('charts/events_by_genre.png', dpi=300, bbox_inches='tight')
            plt.close()
            print("[OK] Chart 1 created: events_by_genre.png")
        else:
            print("[ERROR] No data for genre chart")
        
        # 2. Распределение мероприятий по месяцам
        df_months = self.execute_query("""
            SELECT 
                EXTRACT(YEAR FROM date) AS year,
                EXTRACT(MONTH FROM date) AS month,
                COUNT(id) AS event_count
            FROM events
            GROUP BY year, month
            ORDER BY year, month
        """)
        
        if df_months is not None and not df_months.empty:
            plt.figure(figsize=(12, 6))
            df_months['year_month'] = df_months['year'].astype(int).astype(str) + '-' + df_months['month'].astype(int).astype(str).str.zfill(2)
            plt.plot(df_months['year_month'], df_months['event_count'], marker='o')
            plt.title('Распределение мероприятий по месяцам')
            plt.xlabel('Год-Месяц')
            plt.ylabel('Количество мероприятий')
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig('charts/events_timeline.png', dpi=300, bbox_inches='tight')
            plt.close()
            print("[OK] Chart 2 created: events_timeline.png")
        else:
            print("[ERROR] No data for timeline chart")
        
        # 3. Дополнительная визуализация: топ пользователей по активности
        df_users = self.execute_query("""
            SELECT 
                u.username,
                COUNT(eh.id) AS activity_count,
                SUM(CASE WHEN eh.hasattended = 1 THEN 1 ELSE 0 END) AS attended_count,
                SUM(CASE WHEN eh.isinterested = 1 THEN 1 ELSE 0 END) AS interested_count
            FROM users u
            LEFT JOIN eventhistory eh ON u.id = eh.userid
            GROUP BY u.id, u.username
            ORDER BY activity_count DESC
            LIMIT 10
        """)
        
        if df_users is not None and not df_users.empty:
            plt.figure(figsize=(12, 6))
            df_users_melted = df_users.melt(id_vars=['username'], 
                                          value_vars=['attended_count', 'interested_count'],
                                          var_name='activity_type', 
                                          value_name='count')
            
            sns.barplot(data=df_users_melted, x='username', y='count', hue='activity_type')
            plt.title('Активность пользователей')
            plt.xlabel('Пользователь')
            plt.ylabel('Количество')
            plt.xticks(rotation=45)
            plt.legend(title='Тип активности')
            plt.tight_layout()
            plt.savefig('charts/user_activity.png', dpi=300, bbox_inches='tight')
            plt.close()
            print("[OK] Chart 3 created: user_activity.png")
        else:
            print("[ERROR] No data for user activity chart")
        
        # 4. Рейтинги мероприятий
        df_ratings = self.execute_query("""
            SELECT 
                e.name AS event_name,
                AVG(eh.rate) AS avg_rating,
                COUNT(eh.id) AS rating_count
            FROM events e
            JOIN eventhistory eh ON e.id = eh.eventid
            WHERE eh.rate IS NOT NULL
            GROUP BY e.id, e.name
            HAVING COUNT(eh.id) >= 1
            ORDER BY avg_rating DESC
            LIMIT 10
        """)
        
        if df_ratings is not None and not df_ratings.empty:
            plt.figure(figsize=(12, 6))
            sns.barplot(data=df_ratings, x='avg_rating', y='event_name')
            plt.title('Топ мероприятий по рейтингу')
            plt.xlabel('Средний рейтинг')
            plt.ylabel('Мероприятие')
            plt.tight_layout()
            plt.savefig('charts/top_events_rating.png', dpi=300, bbox_inches='tight')
            plt.close()
            print("[OK] Chart 4 created: top_events_rating.png")
        else:
            print("[ERROR] No data for ratings chart")
        
        # 5. Популярные артисты
        df_artists = self.execute_query("""
            SELECT 
                a.name AS artist_name,
                COUNT(DISTINCT ea.eventid) AS event_count,
                COUNT(DISTINCT fa.userid) AS favorite_count
            FROM artists a
            LEFT JOIN eventartists ea ON a.id = ea.artistid
            LEFT JOIN favoriteartists fa ON a.id = fa.artistid
            GROUP BY a.id, a.name
            ORDER BY favorite_count DESC, event_count DESC
            LIMIT 10
        """)
        
        if df_artists is not None and not df_artists.empty:
            # Создаем subplot для двух графиков
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
            
            # График 1: Количество мероприятий по артистам
            sns.barplot(data=df_artists, x='event_count', y='artist_name', ax=ax1)
            ax1.set_title('Артисты по количеству мероприятий')
            ax1.set_xlabel('Количество мероприятий')
            ax1.set_ylabel('Артист')
            
            # График 2: Количество добавлений в избранное
            sns.barplot(data=df_artists, x='favorite_count', y='artist_name', ax=ax2)
            ax2.set_title('Артисты по популярности')
            ax2.set_xlabel('Количество добавлений в избранное')
            ax2.set_ylabel('')
            
            plt.tight_layout()
            plt.savefig('charts/top_artists.png', dpi=300, bbox_inches='tight')
            plt.close()
            print("[OK] Chart 5 created: top_artists.png")
        else:
            print("[ERROR] No data for artists chart")
        
        print("[OK] Charts saved to charts/ folder")
    
    def close_connection(self):
        """Закрытие соединения с БД"""
        self.cursor.close()
        self.connection.close()

def main():
    # Создание папки для графиков
    os.makedirs('charts', exist_ok=True)
    
    # Инициализация анализатора
    analyzer = TechnoEventsAnalyzer()
    
    try:
        # Выполнение запросов
        analyzer.basic_queries()
        analyzer.analytical_queries()
        analyzer.create_charts()
        
        print("\n" + "="*60)
        print("[OK] ANALYSIS COMPLETED SUCCESSFULLY!")
        print("="*60)
        print("[INFO] Check the 'charts' folder for visualizations")
        print("[INFO] CSV files with results are also saved in 'charts' folder")
        
    except Exception as e:
        print(f"[ERROR] Error during analysis: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        analyzer.close_connection()

if __name__ == "__main__":
    main()