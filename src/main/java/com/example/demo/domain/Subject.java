package com.example.demo.domain;

/** Предмет ОРТ (математика, аналогии, химия...). Предмет 1:N курсы. */
public class Subject extends BaseEntity {

    private String code;
    private String name;
    private boolean mainTest;
    private int maxScore;

    public Subject() {
    }

    public Subject(Integer id, String code, String name) {
        setId(id);
        this.code = code;
        this.name = name;
    }

    public String getCode() {
        return code;
    }

    public void setCode(String code) {
        this.code = code;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    /** true — основной тест ОРТ, false — предметный тест. */
    public boolean isMainTest() {
        return mainTest;
    }

    public void setMainTest(boolean mainTest) {
        this.mainTest = mainTest;
    }

    public int getMaxScore() {
        return maxScore;
    }

    public void setMaxScore(int maxScore) {
        this.maxScore = maxScore;
    }

    @Override
    public String toString() {
        return "Subject{id=" + getId() + ", code='" + code + "', name='" + name + "'}";
    }
}
