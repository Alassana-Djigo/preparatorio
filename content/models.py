from django.core.exceptions import ValidationError
from django.db import models

from academics.models import AdmissionCycle, Provenance, Subject


class Syllabus(Provenance):
    """Programa oficial: os tópicos que uma universidade publica para um concurso e uma área.

    É um dado oficial, com fonte e verificação. Verifica-se por inteiro, depois de comparado
    com o documento, e por isso os itens não têm verificação própria (ADR 0013).
    """

    admission_cycle = models.ForeignKey(
        AdmissionCycle,
        verbose_name="concurso de acesso",
        on_delete=models.PROTECT,
        related_name="syllabi",
    )
    name = models.CharField("nome", max_length=200)

    visibility_paths = ("", "admission_cycle__", "admission_cycle__institution__")

    class Meta(Provenance.Meta):
        ordering = ["name"]
        verbose_name = "programa oficial"
        verbose_name_plural = "programas oficiais"
        constraints = [
            *Provenance.Meta.constraints,
            models.UniqueConstraint(
                fields=["admission_cycle", "name"],
                name="content_syllabus_unique_name_per_cycle",
                violation_error_message="Este concurso já tem um programa com este nome.",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.admission_cycle})"


class TopicQuerySet(models.QuerySet):
    def public(self):
        """Só os tópicos pedidos por um programa oficial que o estudante pode ver (ADR 0013)."""
        return self.filter(syllabus_items__syllabus__in=Syllabus.objects.public()).distinct()


class Topic(models.Model):
    """A matéria tal como nós a ensinamos: uma árvore de tópicos por disciplina.

    As aulas e as perguntas ligam-se aqui. Os programas oficiais apontam para estes tópicos
    através dos itens do programa (SyllabusItem). As regras que atravessam linhas (mesma
    disciplina e sem ciclos) são validadas ao gravar; operações em massa (bulk_create, update)
    saltam esta validação, por isso não se usam aqui sem a repetir.
    """

    class Grade(models.IntegerChoices):
        GRADE_10 = 10, "10.ª classe"
        GRADE_11 = 11, "11.ª classe"
        GRADE_12 = 12, "12.ª classe"

    subject = models.ForeignKey(
        Subject, verbose_name="disciplina", on_delete=models.PROTECT, related_name="topics"
    )
    parent = models.ForeignKey(
        "self",
        verbose_name="tópico superior",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
    )
    grade = models.PositiveSmallIntegerField("classe", choices=Grade, null=True, blank=True)
    title = models.CharField("título", max_length=200)
    position = models.PositiveIntegerField("ordem", default=0)

    objects = TopicQuerySet.as_manager()

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "tópico"
        verbose_name_plural = "tópicos"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(parent__isnull=True) | models.Q(grade__isnull=True),
                name="content_topic_only_top_level_has_grade",
                violation_error_message="Só os tópicos de topo têm classe.",
            ),
            models.CheckConstraint(
                condition=~models.Q(parent=models.F("id")),
                name="content_topic_not_its_own_parent",
                violation_error_message="Um tópico não pode ficar dentro dele próprio.",
            ),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if not self.parent_id:
            return
        if self.subject_id and self.parent.subject_id != self.subject_id:
            raise ValidationError("O tópico superior tem de ser da mesma disciplina.")
        ascendente = self.parent
        while ascendente is not None:
            if self.pk and ascendente.pk == self.pk:
                raise ValidationError("Um tópico não pode ficar dentro dele próprio.")
            ascendente = ascendente.parent


class SyllabusItemQuerySet(models.QuerySet):
    def public(self):
        """Só os itens de programas oficiais que o estudante pode ver."""
        return self.filter(syllabus__in=Syllabus.objects.public())


class SyllabusItem(models.Model):
    """Uma linha do documento oficial, como foi publicada, ligada ao nosso tópico."""

    syllabus = models.ForeignKey(
        Syllabus,
        verbose_name="programa oficial",
        on_delete=models.CASCADE,
        related_name="items",
    )
    topic = models.ForeignKey(
        Topic, verbose_name="tópico", on_delete=models.PROTECT, related_name="syllabus_items"
    )
    official_label = models.CharField("numeração oficial", max_length=20, blank=True)
    official_text = models.CharField("texto oficial", max_length=300)
    position = models.PositiveIntegerField("ordem", default=0)

    objects = SyllabusItemQuerySet.as_manager()

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "item do programa"
        verbose_name_plural = "itens do programa"
        constraints = [
            models.UniqueConstraint(
                fields=["syllabus", "topic"],
                name="content_item_unique_topic_per_syllabus",
                violation_error_message="Este tópico já está neste programa.",
            ),
        ]

    def __str__(self):
        return f"{self.official_label} {self.official_text}".strip()
