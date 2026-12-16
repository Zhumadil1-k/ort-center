package com.example.demo.dto;

import java.util.List;

/** Страница результатов для таблиц с пагинацией. */
public record PageResult<T>(List<T> items, long total, int page, int size) {

    public int pages() {
        return size == 0 ? 0 : (int) Math.ceil((double) total / size);
    }
}
