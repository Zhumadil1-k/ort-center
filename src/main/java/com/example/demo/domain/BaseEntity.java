package com.example.demo.domain;

import java.util.Objects;

/**
 * Базовый класс всех сущностей: идентификатор и равенство по нему.
 * Две сущности равны, если они одного класса и у них одинаковый непустой id.
 * Новая (ещё не сохранённая) сущность с id == null равна только самой себе.
 */
public abstract class BaseEntity {

    private Integer id;

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public boolean isNew() {
        return id == null;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) {
            return true;
        }
        if (o == null || getClass() != o.getClass()) {
            return false;
        }
        BaseEntity other = (BaseEntity) o;
        return id != null && id.equals(other.id);
    }

    @Override
    public int hashCode() {
        // константа по классу: hashCode не меняется после сохранения (когда появляется id)
        return Objects.hash(getClass());
    }
}
