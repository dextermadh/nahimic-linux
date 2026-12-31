# Build locally with `make rpm`. The result contains Nahimic's proprietary runtime: do not redistribute it.
%global debug_package %{nil}

Name:           nahimic-linux
Version:        0.3.10
Release:        3%{?dist}
Summary:        Nahimic speaker effects and equalizer for supported laptops
License:        MIT AND LicenseRef-Nahimic
URL:            https://github.com/wearzdk/nahimic-linux
Source0:        nahimic-linux.tar.gz
Source1:        https://catalog.s.download.windowsupdate.com/d/msdownload/update/driver/drvs/2025/06/5038101c-bafc-45b6-b338-d086f6877059_8ba41f8fd185d004f674891c937eb6b815acb443.cab
Source2:        https://nahimic.helprace.com/resources/SdHjE1CwBkqCwL1qTng83XvmSgyUM3WU8bA3F21ZCfca-wMam1lcLqCrQgAIHtE1DyfpwdnFPjQ5DuRdOgpXLg%%7E%%7E/GenericNahimicRestoreTool.exe
ExclusiveArch:  x86_64

BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  mingw64-gcc-c++
BuildRequires:  mingw64-winpthreads-static
BuildRequires:  pkgconfig(libpulse)
BuildRequires:  cabextract
BuildRequires:  python3
BuildRequires:  systemd-rpm-macros
Requires:       python3
Requires:       python3-pyside6
Requires:       wine-core%{?_isa}
# Holds wineboot and the winmd files; without them Wine's first setup never finishes.
Requires:       wine-common
Requires:       wine-pulseaudio%{?_isa}
Requires:       pipewire
Requires:       pipewire-pulseaudio
Requires:       pipewire-utils
Requires:       pulseaudio-utils
Requires:       wireplumber >= 0.5
Requires:       hicolor-icon-theme

%description
Nahimic audio effects for the built-in speakers of supported laptops, running
the original audio engine through Wine and PipeWire. Unofficial community project.

%prep
echo "f3b1aae44826f85045cff8e085367dd8b48ffb3510e074adf552cc8eafbf8bde  %{SOURCE1}" | sha256sum -c -
echo "5f9c4d9eda54b7f946e331740354f01c043f25408d7053b4c23327c1b5b0a74a  %{SOURCE2}" | sha256sum -c -
%autosetup -n %{name}
python3 packaging/extract_runtime.py %{SOURCE1} %{SOURCE2} runtime

%build
%make_build

%install
%make_install PREFIX=%{_prefix}
install -d %{buildroot}%{_datadir}/%{name}
cp -r runtime/{vendor,vendor-apo3,factory,factory-17AA3DCB,factory-lenovo1,factory-uniwill,factory-apo3} %{buildroot}%{_datadir}/%{name}/

# The service is enabled per user on first launch or next login.
%preun
%systemd_user_preun nahimic.service

%postun
%systemd_user_postun_with_restart nahimic.service

%files
%license %{_datadir}/licenses/%{name}/
%doc %{_datadir}/doc/%{name}/
%{_bindir}/nahimic
%{_prefix}/lib/%{name}/
%{_datadir}/%{name}/
%{_userunitdir}/nahimic.service
%{_datadir}/applications/nahimic.desktop
%{_datadir}/icons/hicolor/scalable/apps/nahimic.svg
%config(noreplace) %{_sysconfdir}/xdg/autostart/nahimic.desktop
