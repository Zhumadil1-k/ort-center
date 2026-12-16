package com.example.demo.service;

import com.example.demo.domain.Enrollment;
import com.example.demo.domain.MockTestResult;
import com.example.demo.domain.Payment;
import com.example.demo.domain.PaymentMethod;
import com.example.demo.domain.PaymentStatus;
import com.example.demo.domain.Student;
import com.example.demo.domain.StudyGroup;
import com.example.demo.dto.CabinetDto;
import com.example.demo.dto.ClientPaymentRequest;
import com.example.demo.dto.CourseOfferDto;
import com.example.demo.dto.EnrollmentDto;
import com.example.demo.dto.GroupOfferDto;
import com.example.demo.dto.PaymentDto;
import com.example.demo.dto.StudentDto;
import com.example.demo.dto.StudentRequest;
import com.example.demo.exception.BusinessException;
import com.example.demo.exception.NotFoundException;
import com.example.demo.pricing.DiscountCalculator;
import com.example.demo.pricing.DiscountCalculator.Discount;
import com.example.demo.repository.CourseRepository;
import com.example.demo.repository.EnrollmentRepository;
import com.example.demo.repository.PaymentRepository;
import com.example.demo.repository.StudentRepository;
import com.example.demo.repository.StudyGroupRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Клиентский сценарий (Customer flow): каталог курсов, регистрация и вход абитуриента,
 * личный кабинет, запись в группу со скидкой, онлайн-оплата и отмена записи.
 * Все зависимости — интерфейсы, внедряются через конструктор.
 */
@Service
public class ClientService {

    private final StudentRepository students;
    private final CourseRepository courses;
    private final StudyGroupRepository groups;
    private final EnrollmentRepository enrollments;
    private final PaymentRepository payments;
    private final DiscountCalculator discounts;

    public ClientService(StudentRepository students, CourseRepository courses, StudyGroupRepository groups,
                         EnrollmentRepository enrollments, PaymentRepository payments, DiscountCalculator discounts) {
        this.students = students;
        this.courses = courses;
        this.groups = groups;
        this.enrollments = enrollments;
        this.payments = payments;
        this.discounts = discounts;
    }

    // ---------------------------------------------------------------- каталог

    /**
     * Каталог активных курсов с открытыми группами.
     * Если передан studentId — для каждой группы считается персональная скидка.
     */
    public List<CourseOfferDto> catalog(Integer studentId) {
        Student student = studentId == null ? null : loadWithEnrollments(studentId);
        Map<Integer, List<StudyGroup>> byCourse = groups.findOpen().stream()
                .collect(Collectors.groupingBy(g -> g.getCourse().getId()));
        return courses.findAllActive().stream()
                .map(c -> CourseOfferDto.from(c, byCourse.getOrDefault(c.getId(), List.of()).stream()
                        .map(g -> GroupOfferDto.from(g, student == null ? Discount.NONE : discounts.best(student, g)))
                        .toList()))
                .toList();
    }

    // ---------------------------------------------------------------- аккаунт

    @Transactional
    public StudentDto register(StudentRequest request) {
        if (students.findByPhone(request.phone()).isPresent()) {
            throw new BusinessException("Абитуриент с телефоном " + request.phone() + " уже зарегистрирован — войдите");
        }
        Student saved = students.save(request.applyTo(new Student()));
        return StudentDto.from(saved);
    }

    public StudentDto login(String phone) {
        return students.findByPhone(phone)
                .map(StudentDto::from)
                .orElseThrow(() -> new NotFoundException("Абитуриент с телефоном " + phone + " не найден. Зарегистрируйтесь"));
    }

    @Transactional
    public StudentDto updateProfile(int studentId, StudentRequest request) {
        Student s = students.findById(studentId).orElseThrow(() -> notFound(studentId));
        students.findByPhone(request.phone())
                .filter(other -> !other.equals(s))
                .ifPresent(other -> {
                    throw new BusinessException("Телефон " + request.phone() + " уже занят другим абитуриентом");
                });
        return StudentDto.from(students.save(request.applyTo(s)));
    }

    public CabinetDto cabinet(int studentId) {
        Student s = loadWithEnrollments(studentId);
        List<EnrollmentDto> list = s.getEnrollments().stream().map(EnrollmentDto::from).toList();
        BigDecimal totalDebt = s.getEnrollments().stream()
                .filter(e -> e.getStatus() != com.example.demo.domain.EnrollmentStatus.DROPPED)
                .map(Enrollment::getDebt)
                .reduce(BigDecimal.ZERO, BigDecimal::add);
        List<MockTestResult> tests = students.findMockResults(studentId);
        Integer best = tests.stream().map(MockTestResult::score).max(Integer::compare).orElse(null);
        return new CabinetDto(StudentDto.from(s), list, tests, totalDebt, best);
    }

    // ---------------------------------------------------------------- запись и оплата

    /** Запись в группу. Скидку выбирает DiscountCalculator, правила проверяет сущность Enrollment. */
    @Transactional
    public EnrollmentDto enroll(int studentId, int groupId) {
        Student student = loadWithEnrollments(studentId);
        StudyGroup group = groups.findById(groupId)
                .orElseThrow(() -> new NotFoundException("Группа " + groupId + " не найдена"));
        Discount discount = discounts.best(student, group);

        Enrollment enrollment = student.findEnrollment(group)
                .map(old -> {
                    old.reactivate(discount.pct());
                    return old;
                })
                .orElseGet(() -> Enrollment.create(student, group, discount.pct()));
        return EnrollmentDto.from(enrollments.save(enrollment));
    }

    /** Онлайн-оплата: создаётся в статусе PENDING, администратор подтверждает её в админ-панели. */
    @Transactional
    public PaymentDto pay(int studentId, int enrollmentId, ClientPaymentRequest request) {
        Enrollment enrollment = ownEnrollment(studentId, enrollmentId);
        Payment payment = new Payment(request.amount(), PaymentMethod.fromCode(request.method()), PaymentStatus.PENDING);
        payment.setNote("онлайн-оплата из личного кабинета");
        enrollment.addPayment(payment);          // проверка: запись не отменена, нет переплаты
        return PaymentDto.from(payments.save(payment));
    }

    @Transactional
    public EnrollmentDto cancel(int studentId, int enrollmentId) {
        Enrollment enrollment = ownEnrollment(studentId, enrollmentId);
        enrollment.cancel();                     // проверка: активна и без проведённых оплат
        // неподтверждённые оплаты отменённой записи тоже отменяются
        enrollment.getPayments().stream()
                .filter(p -> p.getStatus() == PaymentStatus.PENDING)
                .forEach(p -> {
                    p.refund();
                    payments.save(p);
                });
        return EnrollmentDto.from(enrollments.save(enrollment));
    }

    // ---------------------------------------------------------------- helpers

    private Student loadWithEnrollments(int studentId) {
        Student s = students.findById(studentId).orElseThrow(() -> notFound(studentId));
        enrollments.findByStudentId(studentId).forEach(s::addEnrollment);
        return s;
    }

    /** Запись должна принадлежать этому абитуриенту (нельзя оплатить или отменить чужую). */
    private Enrollment ownEnrollment(int studentId, int enrollmentId) {
        Enrollment e = enrollments.findById(enrollmentId)
                .orElseThrow(() -> new NotFoundException("Запись " + enrollmentId + " не найдена"));
        if (e.getStudent().getId() != studentId) {
            throw new NotFoundException("Запись " + enrollmentId + " не найдена");
        }
        return e;
    }

    private static NotFoundException notFound(int id) {
        return new NotFoundException("Абитуриент " + id + " не найден");
    }
}
