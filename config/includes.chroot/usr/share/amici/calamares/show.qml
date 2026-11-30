import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function onActivate() { presentation.currentSlide = 0 }
    function onLeave() { }

    Timer {
        interval: 8000
        running: true
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Rectangle { anchors.fill: parent; color: "#0b0f24"; z: -1 }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Amici — твой друг, который живёт рядом"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Место, где дружба становится цифровой, а моменты — вечными. Где технологии работают тихо, не мешая радости общения."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Профиль — твой цифровой дом"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Amici — не просто соцсеть. Это маленький дом в твоём телефоне. Свой свет в окне. Место, куда возвращаешься не потому что «надо», а потому что здесь дышится легко.\n\nТы сам решаешь, кто может заглянуть в твой мир: только ты, только друзья или весь свет вокруг."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Лента — дыхание твоего дня"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Каждый пост, фото, музыка, воспоминание — как дыхание твоего дня. Улыбка друга в сторис, песня, которую он только что добавил, место, куда зовёт дорога.\n\nПосты живут столько, сколько нужно — потом мягко уходят в архив, освобождая место для нового света."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Чат — дверь в мир близких"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Открываешь чат — и будто заходишь в соседнюю комнату. Голосовые сообщения, видео, исчезающие слова для секретов.\n\nКапсулы времени: письмо откроется через год — и вернёт вас в тот момент."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Memories — светлые моменты"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Истории друзей — как солнечные лучи твоей жизни. Первый шаг питомца, закат на море, улыбка любимого человека.\n\nМожно хранить для себя или делиться. Каждое воспоминание — маленькая лампочка радости."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Путешествия, которые трогают душу"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Мир огромен, но с Amici он становится ближе.\n\nAmiciGo — твой личный путеводитель по местам, которые тронули душу: тихие кафе, скрытые парки, узкие улочки.\n\nAmiciTrip — мир дорог, где можно быть пассажиром или водителем, помогающим другим."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Музыка — река настроений"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Создай плейлист из YouTube — Amici сам подхватит автора и название. Слушай музыку, пока листаешь ленту, пишешь друзьям или мечтаешь.\n\nНайдёшь мелодию у друга? Касание — и она уже твоя."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Amici Vita — забота о теле и душе"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Ты вводишь данные, цели, возможности, ограничения. Система подбирает путь, который только твой: тренировки, питание, вода — всё с любовью.\n\nКаждый день — маленькая победа, каждая победа — радость."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "И многое другое..."
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Финансы — жизнь, упорядоченная по-тихому.\nИгры — радость в мелочах, мини-игры с друзьями.\nБезопасность — доверие прежде всего: ты решаешь, кто входит, твои секреты под замком."
        }
    }

    Slide {
        Rectangle {
            width: 70; height: 70; radius: 35
            color: "#8f7bff"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { to: 1.15; duration: 1400; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 100
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 28
            text: "Зачем всё это?"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.08 + 160
            width: parent.width * 0.82
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#d6d2fa"
            font.pixelSize: 19
            lineHeight: 1.25
            text: "Потому что жизнь — это не только посты и лайки. Иногда нужно место, где тебя слышат, понимают, помогают оставаться собой.\n\nЗаходи потихоньку. Я уже поставил чайник. И оставил свет в окне — только для тебя.\n\nС любовью, твой Amici"
        }
    }
}
