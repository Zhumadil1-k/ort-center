package com.example.demo.repository;

import java.util.List;
import java.util.Optional;

/**
 * Общий контракт CRUD для всех репозиториев (паттерн Repository).
 * Сервисы зависят только от интерфейсов, а не от JdbcTemplate:
 * реализацию можно заменить (Spring Data, другая БД, заглушка в тестах), не трогая бизнес-логику.
 *
 * @param <T>  тип сущности
 * @param <ID> тип первичного ключа
 */
public interface CrudRepository<T, ID> {

    Optional<T> findById(ID id);

    List<T> findAll();

    /** INSERT, если у сущности нет id, иначе UPDATE. Возвращает сохранённую сущность с id. */
    T save(T entity);

    /** @return true, если строка была удалена */
    boolean deleteById(ID id);

    long count();
}
