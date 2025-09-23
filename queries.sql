    -- 1. Количество пользователей по странам
    SELECT c.Name AS Country, COUNT(u.Id) AS UserCount
    FROM users u
    JOIN locations l ON u.LocationId = l.Id
    JOIN countries c ON l.CountryId = c.Id
    GROUP BY c.Name
    ORDER BY UserCount DESC;

    -- 2. Топ-5 самых популярных жанров мероприятий
    SELECT g.Name AS Genre, COUNT(e.Id) AS EventCount
    FROM events e
    JOIN genres g ON e.GenreId = g.Id
    GROUP BY g.Name
    ORDER BY EventCount DESC
    LIMIT 5;

    -- 3. Распределение мероприятий по месяцам
    SELECT 
        EXTRACT(YEAR FROM Date) AS Year,
        EXTRACT(MONTH FROM Date) AS Month,
        COUNT(Id) AS EventCount
    FROM events
    GROUP BY Year, Month
    ORDER BY Year, Month;

    -- 4. Средний рейтинг мероприятий по жанрам
    SELECT g.Name AS Genre, AVG(eh.Rate) AS AvgRating
    FROM eventhistory eh
    JOIN events e ON eh.EventId = e.Id
    JOIN genres g ON e.GenreId = g.Id
    WHERE eh.Rate IS NOT NULL
    GROUP BY g.Name
    ORDER BY AvgRating DESC;

    -- 5. Топ-10 самых активных пользователей (по количеству посещенных мероприятий)
    SELECT u.UserName, COUNT(eh.Id) AS EventsAttended
    FROM eventhistory eh
    JOIN users u ON eh.UserId = u.Id
    WHERE eh.HasAttended = 1
    GROUP BY u.Id, u.UserName
    ORDER BY EventsAttended DESC
    LIMIT 10;

    -- 6. Количество мероприятий по локациям
    SELECT l.Name AS Location, c.Name AS Country, COUNT(e.Id) AS EventCount
    FROM events e
    JOIN locations l ON e.LocationId = l.Id
    JOIN countries c ON l.CountryId = c.Id
    GROUP BY l.Name, c.Name
    ORDER BY EventCount DESC;

    -- 7. Статистика интересов пользователей
    SELECT 
        SUM(IsInterested) AS TotalInterested,
        SUM(HasAttended) AS TotalAttended,
        COUNT(*) AS TotalEvents
    FROM eventhistory;

    -- 8. Топ-5 самых популярных артистов
    SELECT a.Name AS Artist, COUNT(ea.EventId) AS EventsCount
    FROM artists a
    JOIN eventartists ea ON a.Id = ea.ArtistId
    GROUP BY a.Id, a.Name
    ORDER BY EventsCount DESC
    LIMIT 5;

    -- 9. Распределение пользователей по дате регистрации
    SELECT 
        EXTRACT(YEAR FROM RegistrationDate) AS Year,
        EXTRACT(MONTH FROM RegistrationDate) AS Month,
        COUNT(Id) AS NewUsers
    FROM users
    GROUP BY Year, Month
    ORDER BY Year, Month;

    -- 10. Соотношение интересов к посещениям по жанрам
    SELECT 
        g.Name AS Genre,
        SUM(eh.IsInterested) AS InterestedCount,
        SUM(eh.HasAttended) AS AttendedCount,
        ROUND(SUM(eh.HasAttended) * 100.0 / NULLIF(SUM(eh.IsInterested), 0), 2) AS ConversionRate
    FROM eventhistory eh
    JOIN events e ON eh.EventId = e.Id
    JOIN genres g ON e.GenreId = g.Id
    GROUP BY g.Name
    HAVING SUM(eh.IsInterested) > 0
    ORDER BY ConversionRate DESC;