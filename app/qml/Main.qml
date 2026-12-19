// Chameleon Tweaks' window: Kirigami and Kirigami Addons (FormCard).
// The catalogs, apps and actions come from the Python side (the "backend" object).
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard

Kirigami.ApplicationWindow {
    id: root

    required property var backend

    title: backend.appName
    width: Kirigami.Units.gridUnit * 38
    height: Kirigami.Units.gridUnit * 40
    minimumWidth: Kirigami.Units.gridUnit * 26
    minimumHeight: Kirigami.Units.gridUnit * 26

    // Rounder cards than Kirigami's default, the look of all Chameleon apps
    readonly property real cardRadius: Kirigami.Units.cornerRadius * 2.5

    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.ToolBar
    pageStack.initialPage: page

    Connections {
        target: root.backend
        function onMessage(text, kind) {
            banner.text = text;
            banner.type = kind === "positive" ? Kirigami.MessageType.Positive
                        : kind === "error" ? Kirigami.MessageType.Error
                        : Kirigami.MessageType.Information;
            banner.visible = true;
        }
    }

    // Closing while zypper runs would leave the operation without its window
    onClosing: close => {
        if (backend.busy) {
            close.accepted = false;
            banner.text = qsTr("An operation is still running. Wait until it has finished.");
            banner.type = Kirigami.MessageType.Information;
            banner.visible = true;
        }
    }

    FormCard.FormCardPage {
        id: page

        title: root.backend.appName

        actions: [
            Kirigami.Action {
                text: qsTr("Check for New Apps")
                icon.name: "view-refresh"
                tooltip: qsTr("Download the current list of apps (asks for your password)")
                enabled: root.backend.canRefresh && !root.backend.busy
                onTriggered: root.backend.refresh()
            },
            Kirigami.Action {
                id: listsAction
                text: qsTr("Lists")
                icon.name: "view-list-details"
                tooltip: qsTr("Choose which app lists to show")
                enabled: !root.backend.busy
            }
        ]

        // One checkable entry per catalog under "Lists" (catalogs can come and go)
        Instantiator {
            model: root.backend.lists
            delegate: Kirigami.Action {
                required property var modelData
                text: modelData.adminHidden ? qsTr("%1 (hidden by your administrator)").arg(modelData.name) : modelData.name
                checkable: true
                checked: modelData.shown && !modelData.adminHidden
                enabled: !modelData.adminHidden
                tooltip: modelData.source
                onTriggered: root.backend.showList(modelData.id, checked)
            }
            onObjectAdded: (index, object) => listsAction.children = Array.from(listsAction.children).concat([object])
            onObjectRemoved: (index, object) => listsAction.children = Array.from(listsAction.children).filter(o => o !== object)
        }

        header: ColumnLayout {
            spacing: 0

            Repeater {
                model: root.backend.notices
                delegate: Kirigami.InlineMessage {
                    required property string modelData
                    Layout.fillWidth: true
                    position: Kirigami.InlineMessage.Position.Header
                    type: Kirigami.MessageType.Warning
                    text: modelData
                    visible: true
                }
            }

            Kirigami.InlineMessage {
                id: banner
                Layout.fillWidth: true
                position: Kirigami.InlineMessage.Position.Header
                showCloseButton: true
                visible: false
            }

            Controls.ProgressBar {
                Layout.fillWidth: true
                indeterminate: true
                visible: root.backend.busy
            }
        }

        FormCard.FormSectionText {
            text: root.backend.intro
        }

        FormCard.FormSectionText {
            visible: root.backend.busy
            text: root.backend.status
            font.weight: Font.DemiBold
        }

        // ----- one section per catalog -----
        Repeater {
            model: root.backend.catalogs

            delegate: ColumnLayout {
                id: catalogItem
                required property var modelData
                Layout.fillWidth: true
                spacing: 0

                FormCard.FormHeader {
                    title: catalogItem.modelData.title
                }

                FormCard.FormCard {
                    _cornerRadius: cardWidthRestricted ? root.cardRadius : 0
                    visible: catalogItem.modelData.description !== "" || catalogItem.modelData.notice !== ""

                    FormCard.FormTextDelegate {
                        visible: catalogItem.modelData.description !== ""
                        text: catalogItem.modelData.description
                        textItem.wrapMode: Text.Wrap
                    }

                    FormCard.FormTextDelegate {
                        visible: catalogItem.modelData.notice !== ""
                        icon.name: "dialog-information"
                        text: catalogItem.modelData.notice
                        textItem.wrapMode: Text.Wrap
                    }

                    FormCard.FormButtonDelegate {
                        visible: catalogItem.modelData.canAdd
                        enabled: !root.backend.busy
                        icon.name: "list-add"
                        text: catalogItem.modelData.addText
                        onClicked: {
                            addDialog.catalogId = catalogItem.modelData.id;
                            addDialog.subtitle = root.backend.addRepositoryText(catalogItem.modelData.id);
                            addDialog.open();
                        }
                    }
                }

                FormCard.FormCard {
                    Layout.topMargin: catalogItem.modelData.description !== "" || catalogItem.modelData.notice !== ""
                                      ? Kirigami.Units.largeSpacing : 0
                    _cornerRadius: cardWidthRestricted ? root.cardRadius : 0
                    visible: catalogItem.modelData.apps.length > 0

                    Repeater {
                        model: catalogItem.modelData.apps

                        delegate: ColumnLayout {
                            id: appItem
                            required property var modelData
                            required property int index
                            Layout.fillWidth: true
                            spacing: 0
                            // Pass the card's rounding on to the row, as FormCard does for rows placed in it directly
                            readonly property real _cornerRadius: root.cardRadius
                            readonly property Item _firstVisibleItem: index === 0 ? appRow : null
                            readonly property Item _lastVisibleItem: index === catalogItem.modelData.apps.length - 1 ? appRow : null

                            FormCard.FormDelegateSeparator {
                                visible: appItem.index > 0
                            }

                            FormCard.AbstractFormDelegate {
                                id: appRow
                                Layout.fillWidth: true
                                enabled: !root.backend.busy
                                background: null

                                contentItem: RowLayout {
                                    spacing: Kirigami.Units.largeSpacing

                                    Kirigami.Icon {
                                        source: appItem.modelData.icon
                                        fallback: "applications-system"
                                        Layout.preferredWidth: Kirigami.Units.iconSizes.large
                                        Layout.preferredHeight: Kirigami.Units.iconSizes.large
                                        Layout.alignment: Qt.AlignTop
                                    }

                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: Kirigami.Units.smallSpacing

                                        Controls.Label {
                                            Layout.fillWidth: true
                                            text: appItem.modelData.name
                                            font.weight: Font.DemiBold
                                            elide: Text.ElideRight
                                        }
                                        Controls.Label {
                                            Layout.fillWidth: true
                                            text: appItem.modelData.summary
                                            wrapMode: Text.Wrap
                                        }
                                        Controls.Label {
                                            Layout.fillWidth: true
                                            text: appItem.modelData.state + "  ·  " + appItem.modelData.package
                                            color: appItem.modelData.installed ? Kirigami.Theme.positiveTextColor
                                                                               : Kirigami.Theme.disabledTextColor
                                            font: Kirigami.Theme.smallFont
                                        }
                                    }

                                    ColumnLayout {
                                        Layout.alignment: Qt.AlignTop
                                        spacing: Kirigami.Units.smallSpacing

                                        Controls.Button {
                                            Layout.fillWidth: true
                                            Layout.preferredWidth: Kirigami.Units.gridUnit * 6
                                            visible: appItem.modelData.installed && appItem.modelData.canOpen
                                            text: qsTr("Open")
                                            icon.name: "system-run"
                                            onClicked: root.backend.openApp(appItem.modelData.package)
                                        }
                                        Controls.Button {
                                            Layout.fillWidth: true
                                            Layout.preferredWidth: Kirigami.Units.gridUnit * 6
                                            visible: appItem.modelData.installed
                                            text: qsTr("Remove")
                                            icon.name: "edit-delete-remove"
                                            onClicked: packageDialog.ask("remove", appItem.modelData)
                                        }
                                        Controls.Button {
                                            Layout.fillWidth: true
                                            Layout.preferredWidth: Kirigami.Units.gridUnit * 6
                                            visible: !appItem.modelData.installed && appItem.modelData.available
                                            text: qsTr("Install")
                                            icon.name: "download"
                                            highlighted: true
                                            onClicked: packageDialog.ask("install", appItem.modelData)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        FormCard.FormSectionText {
            visible: root.backend.summary !== ""
            text: root.backend.summary
        }

        // zypper's output, while it runs and when something went wrong
        FormCard.FormHeader {
            visible: root.backend.output !== ""
            title: qsTr("Details")
        }

        FormCard.FormCard {
            visible: root.backend.output !== ""
            _cornerRadius: cardWidthRestricted ? root.cardRadius : 0

            Controls.TextArea {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 10
                readOnly: true
                wrapMode: TextEdit.Wrap
                font.family: "monospace"
                text: root.backend.output
                background: null
                onTextChanged: cursorPosition = length
            }
        }

        FormCard.FormSectionText {
            text: root.backend.appName + " " + root.backend.version + " · "
                  + qsTr("a community project, not an official openSUSE product")
        }
    }

    Kirigami.PromptDialog {
        id: packageDialog
        objectName: "packageDialog"

        property string action: ""
        property string packageName: ""

        function ask(what, app) {
            action = what;
            packageName = app.package;
            title = (what === "install" ? qsTr("Install %1?") : qsTr("Remove %1?")).arg(app.name);
            subtitle = qsTr("This runs:\nsudo zypper %1 %2").arg(what).arg(app.package);
            open();
        }

        dialogType: packageDialog.action === "remove" ? Kirigami.PromptDialog.Warning : Kirigami.PromptDialog.None
        standardButtons: Kirigami.Dialog.Cancel
        customFooterActions: [
            Kirigami.Action {
                text: packageDialog.action === "install" ? qsTr("Install") : qsTr("Remove")
                icon.name: packageDialog.action === "install" ? "download" : "edit-delete-remove"
                onTriggered: {
                    packageDialog.close();
                    banner.visible = false;
                    root.backend.changePackage(packageDialog.action, packageDialog.packageName);
                }
            }
        ]
    }

    Kirigami.PromptDialog {
        id: addDialog

        property string catalogId: ""

        title: qsTr("Add the repository?")
        standardButtons: Kirigami.Dialog.Cancel
        customFooterActions: [
            Kirigami.Action {
                text: qsTr("Add Repository")
                icon.name: "list-add"
                onTriggered: {
                    addDialog.close();
                    banner.visible = false;
                    root.backend.addRepository(addDialog.catalogId);
                }
            }
        ]
    }
}
