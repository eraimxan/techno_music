import pandas as pd
import psycopg2
from sqlalchemy import create_engine, text
import os
import sys

# Устанавливаем кодировку UTF-8 для вывода
sys.stdout.reconfigure(encoding='utf-8')

class DataLoader:
    def __init__(self):
        self.db_config = {
            'host': 'localhost',
            'database': 'techno_events',
            'user': 'postgres',
            'password': '2005',  # ЗАМЕНИТЕ НА ВАШ ПАРОЛЬ
            'port': '5432'
        }
        self.connection_string = f"postgresql://{self.db_config['user']}:{self.db_config['password']}@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
        self.engine = create_engine(self.connection_string)
    
    def get_existing_ids(self, table_name, id_column='id'):
        """Получить существующие ID из таблицы"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(f"SELECT {id_column} FROM {table_name}"))
                return set(row[0] for row in result)
        except Exception as e:
            print(f"Error getting existing IDs from {table_name}: {e}")
            return set()
    
    def clean_data(self, df, table_name):
        """Очистка данных перед загрузкой"""
        print(f"Cleaning data for {table_name}")
        
        # Приводим названия колонок к нижнему регистру для PostgreSQL
        df.columns = df.columns.str.lower()
        
        # Удаление дубликатов
        df = df.drop_duplicates()
        
        # Замена NaN значений
        df = df.fillna('')
        
        # Специальная обработка для каждой таблицы
        if table_name == 'eventhistory':
            # Для rate: заменяем 0 на NULL (None)
            if 'rate' in df.columns:
                df['rate'] = df['rate'].replace(0, None)
        
        # Приведение типов данных
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
        if 'registrationdate' in df.columns:
            df['registrationdate'] = pd.to_datetime(df['registrationdate'], errors='coerce')
        
        # Для булевых значений
        bool_columns = ['hasattended', 'isinterested']
        for col in bool_columns:
            if col in df.columns:
                df[col] = df[col].astype(int)
        
        print(f"Columns after cleaning: {list(df.columns)}")
        return df
    
    def validate_foreign_keys(self, df, table_name):
        """Проверка целостности внешних ключей"""
        print(f"Validating foreign keys for {table_name}")
        
        # Получаем существующие ID из связанных таблиц
        existing_users = self.get_existing_ids('users')
        existing_artists = self.get_existing_ids('artists')
        existing_events = self.get_existing_ids('events')
        existing_genres = self.get_existing_ids('genres')
        existing_locations = self.get_existing_ids('locations')
        
        initial_count = len(df)
        
        # Фильтруем данные в зависимости от таблицы
        if table_name == 'favoriteartists':
            df = df[df['userid'].isin(existing_users) & df['artistid'].isin(existing_artists)]
        elif table_name == 'eventartists':
            df = df[df['eventid'].isin(existing_events) & df['artistid'].isin(existing_artists)]
        elif table_name == 'eventhistory':
            df = df[df['userid'].isin(existing_users) & df['eventid'].isin(existing_events)]
        elif table_name == 'favoritegenres':
            df = df[df['userid'].isin(existing_users) & df['genreid'].isin(existing_genres)]
        elif table_name == 'events':
            df = df[df['locationid'].isin(existing_locations) & df['genreid'].isin(existing_genres)]
        elif table_name == 'users':
            df = df[df['locationid'].isin(existing_locations)]
        
        filtered_count = len(df)
        if initial_count != filtered_count:
            print(f"Filtered out {initial_count - filtered_count} rows with invalid foreign keys")
        
        return df
    
    def load_csv_to_db(self, csv_file, table_name):
        """Загрузка CSV файла в базу данных"""
        try:
            # Чтение CSV с правильной кодировкой
            csv_path = f'data/{csv_file}'
            if not os.path.exists(csv_path):
                print(f"File {csv_path} not found, skipping...")
                return
            
            # Специальная обработка для artists.csv
            if csv_file == 'artists.csv':
                # Пробуем разные параметры для чтения проблемного CSV
                try:
                    # Сначала пробуем стандартное чтение
                    df = pd.read_csv(csv_path, encoding='utf-8', on_bad_lines='skip')
                except:
                    try:
                        # Пробуем с другим разделителем или кавычками
                        df = pd.read_csv(csv_path, encoding='utf-8', quoting=1, escapechar='\\')
                    except:
                        # Последняя попытка - читаем как фиксированную ширину
                        with open(csv_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                        # Берем только первые 3 колонки (Id, Name, Bio)
                        data = []
                        for line in lines[1:]:  # Пропускаем заголовок
                            parts = line.strip().split(',', 2)  # Разделяем только на 3 части
                            if len(parts) >= 2:
                                data.append(parts[:3])  # Берем максимум 3 колонки
                        df = pd.DataFrame(data, columns=['Id', 'Name', 'Bio'])
            else:
                # Для остальных файлов - стандартное чтение
                encodings = ['utf-8', 'latin-1', 'cp1251', 'iso-8859-1']
                df = None
                
                for encoding in encodings:
                    try:
                        df = pd.read_csv(csv_path, encoding=encoding, on_bad_lines='skip')
                        print(f"Successfully loaded {csv_file} with encoding {encoding}")
                        break
                    except UnicodeDecodeError:
                        continue
            
            if df is None or df.empty:
                print(f"Could not read {csv_file} or file is empty")
                return
                
            print(f"Loaded {len(df)} rows from {csv_file}")
            print(f"Original columns: {list(df.columns)}")
            
            # Очистка данных
            df = self.clean_data(df, table_name)
            
            # Проверка внешних ключей для таблиц с зависимостями
            if table_name in ['favoriteartists', 'eventartists', 'eventhistory', 'favoritegenres', 'events', 'users']:
                df = self.validate_foreign_keys(df, table_name)
            
            if df.empty:
                print(f"No valid data to insert into {table_name} after foreign key validation")
                return
            
            # Загрузка в БД с обработкой ошибок
            try:
                df.to_sql(table_name, self.engine, if_exists='append', index=False, method='multi')
                print(f"✅ Successfully loaded {len(df)} rows into {table_name}")
            except Exception as e:
                print(f"❌ Error during bulk insert: {e}")
                # Пробуем вставлять по одной строке
                self.insert_row_by_row(df, table_name)
            
        except Exception as e:
            print(f"❌ Error loading {csv_file}: {str(e)}")
    
    def insert_row_by_row(self, df, table_name):
        """Вставка данных построчно для обработки ошибок"""
        print(f"Trying row-by-row insertion for {table_name}")
        success_count = 0
        
        with self.engine.connect() as conn:
            # Начинаем новую транзакцию
            trans = conn.begin()
            try:
                for index, row in df.iterrows():
                    try:
                        # Создаем SQL запрос для одной строки
                        columns = ', '.join(row.index)
                        placeholders = ', '.join([f':{col}' for col in row.index])
                        query = text(f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})")
                        
                        # Выполняем запрос
                        conn.execute(query, row.to_dict())
                        success_count += 1
                    except Exception as e:
                        print(f"❌ Failed to insert row {index}: {e}")
                        # Откатываем текущую транзакцию и начинаем новую
                        trans.rollback()
                        trans = conn.begin()
                        continue
                
                # Фиксируем успешные изменения
                trans.commit()
                print(f"✅ Successfully inserted {success_count} out of {len(df)} rows into {table_name}")
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Transaction failed: {e}")
    
    def check_table_exists(self, table_name):
        """Проверка существования таблицы - ИСПРАВЛЕННАЯ ВЕРСИЯ"""
        try:
            with self.engine.connect() as conn:
                # ИСПРАВЛЕННЫЙ ЗАПРОС
                result = conn.execute(text(f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '{table_name}')"))
                return result.scalar()
        except Exception as e:
            print(f"Error checking table {table_name}: {e}")
            return False
    
    def truncate_table(self, table_name):
        """Очистка таблицы"""
        try:
            with self.engine.connect() as conn:
                conn.execute(text(f"TRUNCATE TABLE {table_name} CASCADE"))
                conn.commit()
                print(f"✅ Table {table_name} truncated")
        except Exception as e:
            print(f"❌ Error truncating {table_name}: {e}")
    
    def load_all_data(self):
        """Загрузка всех данных в правильном порядке с учетом внешних ключей"""
        # Сначала очистим все таблицы в правильном порядке (обратном зависимостям)
        tables_to_truncate = [
            'eventartists', 'favoritegenres', 'favoriteartists', 'eventhistory',
            'events', 'artists', 'users', 'locations', 'genres', 'countries'
        ]
        
        print("Cleaning existing data...")
        for table in tables_to_truncate:
            if self.check_table_exists(table):
                self.truncate_table(table)
        
        print("\nStarting data loading process...")
        
        tables_order = [
            ('countries.csv', 'countries'),
            ('genres.csv', 'genres'),
            ('locations.csv', 'locations'),
            ('users.csv', 'users'),
            ('artists.csv', 'artists'),
            ('events.csv', 'events'),
            ('eventhistory.csv', 'eventhistory'),
            ('favoriteartists.csv', 'favoriteartists'),
            ('favoritegenres.csv', 'favoritegenres'),
            ('eventartists.csv', 'eventartists')
        ]
        
        for csv_file, table_name in tables_order:
            print(f"\n{'='*50}")
            print(f"Processing: {csv_file} -> {table_name}")
            self.load_csv_to_db(csv_file, table_name)

if __name__ == "__main__":
    # Проверяем подключение к БД
    try:
        loader = DataLoader()
        print("✅ Database connection successful")
        loader.load_all_data()
        print("\n🎉 Data loading completed!")
    except Exception as e:
        print(f"❌ Critical error: {e}")