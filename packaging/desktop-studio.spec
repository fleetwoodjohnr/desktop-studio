%global extensiondir %{_datadir}/gnome-shell/extensions/desktop-studio@jrf.local

Name:           desktop-studio
Version:        0.1.0
Release:        1%{?dist}
Summary:        GNOME desktop widgets, launchers and customization
License:        GPL-3.0-or-later
URL:            https://github.com/fleetwoodjohnr/desktop-studio
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  systemd-rpm-macros
BuildRequires:  glib2
BuildRequires:  desktop-file-utils
BuildRequires:  appstream
Requires:       gnome-shell >= 50
Requires:       gnome-shell < 52
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita >= 1.9
Requires:       gvfs
Requires:       desktop-file-utils
Recommends:     vte291-gtk4
Recommends:     evolution-data-server
Recommends:     python3-dateutil
Recommends:     gnome-shell-extension-dash-to-dock

%description
Create desktop launchers, arrange interactive widgets, and manage desktop
styles on Fedora Workstation. Includes the GTK application, its GNOME Shell
extension and a per-user widget data service.

%prep
%autosetup

%install
install -d %{buildroot}%{python3_sitelib} %{buildroot}%{_bindir} %{buildroot}%{extensiondir}
cp -a desktop_studio %{buildroot}%{python3_sitelib}/
cp -a extension/. %{buildroot}%{extensiondir}/
glib-compile-schemas --strict %{buildroot}%{extensiondir}/schemas
install -m755 bin/desktop-studio{,d,-clive} %{buildroot}%{_bindir}/
install -Dm755 bin/setup-clive %{buildroot}%{_datadir}/%{name}/bin/setup-clive
install -Dm644 requirements-clive.txt %{buildroot}%{_datadir}/%{name}/requirements-clive.txt
printf '#!/bin/sh\nexec %{_datadir}/%{name}/bin/setup-clive "$@"\n' > %{buildroot}%{_bindir}/desktop-studio-setup-clive
chmod 755 %{buildroot}%{_bindir}/desktop-studio-setup-clive
install -Dm644 packaging/org.jrf.DesktopStudio.desktop %{buildroot}%{_datadir}/applications/org.jrf.DesktopStudio.desktop
install -Dm644 packaging/icons/org.jrf.DesktopStudio.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.jrf.DesktopStudio.svg
install -Dm644 packaging/org.jrf.DesktopStudio.metainfo.xml %{buildroot}%{_metainfodir}/org.jrf.DesktopStudio.metainfo.xml
install -d %{buildroot}%{_userunitdir} %{buildroot}%{_datadir}/dbus-1/services
for template in packaging/systemd/*.service.in; do
    unit=$(basename "$template" .in)
    sed 's|@SRC_DIR@|%{_prefix}|g' "$template" > "%{buildroot}%{_userunitdir}/$unit"
done
cat > %{buildroot}%{_datadir}/dbus-1/services/org.jrf.DesktopStudio.Clive.service <<SERVICE
[D-BUS Service]
Name=org.jrf.DesktopStudio.Clive
Exec=%{_bindir}/desktop-studio-clive
SystemdService=desktop-studio-clive.service
SERVICE

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/org.jrf.DesktopStudio.desktop
appstreamcli validate --no-net %{buildroot}%{_metainfodir}/org.jrf.DesktopStudio.metainfo.xml

%preun
%systemd_user_preun desktop-studiod.service desktop-studio-clive.service

%postun
%systemd_user_postun_with_restart desktop-studiod.service desktop-studio-clive.service

%files
%license LICENSE
%doc README.md
%{python3_sitelib}/desktop_studio/
%{_bindir}/desktop-studio
%{_bindir}/desktop-studiod
%{_bindir}/desktop-studio-clive
%{_bindir}/desktop-studio-setup-clive
%{_datadir}/%{name}/
%{_userunitdir}/desktop-studiod.service
%{_userunitdir}/desktop-studio-clive.service
%{_datadir}/dbus-1/services/org.jrf.DesktopStudio.Clive.service
%{extensiondir}/
%{_datadir}/applications/org.jrf.DesktopStudio.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.jrf.DesktopStudio.svg
%{_metainfodir}/org.jrf.DesktopStudio.metainfo.xml
