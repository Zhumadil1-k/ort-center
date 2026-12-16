package com.example.demo.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.http.MediaType;
import org.springframework.http.converter.AbstractHttpMessageConverter;
import org.springframework.http.converter.HttpMessageConverters;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/**
 * 1) CORS для dev-сервера фронтенда (Vite, порт 5173).
 * 2) JSON отдаётся с "charset=UTF-8" в Content-Type: иначе Windows PowerShell 5.1
 *    (Invoke-RestMethod) читает ответ как ISO-8859-1 и показывает кириллицу кракозябрами.
 */
@Configuration
public class WebConfig implements WebMvcConfigurer {

    private static final MediaType JSON_UTF8 = new MediaType("application", "json", StandardCharsets.UTF_8);

    @Override
    public void addCorsMappings(CorsRegistry registry) {
        registry.addMapping("/api/**")
                .allowedOrigins("http://localhost:5173", "http://127.0.0.1:5173")
                .allowedMethods("GET", "POST", "PUT", "PATCH", "DELETE");
    }

    @Override
    public void configureMessageConverters(HttpMessageConverters.ServerBuilder builder) {
        builder.configureMessageConvertersList(converters -> converters.forEach(c -> {
            if (c instanceof AbstractHttpMessageConverter<?> conv
                    && conv.getSupportedMediaTypes().contains(MediaType.APPLICATION_JSON)) {
                List<MediaType> types = new ArrayList<>(conv.getSupportedMediaTypes());
                types.add(0, JSON_UTF8);
                conv.setSupportedMediaTypes(types);
            }
        }));
    }
}
