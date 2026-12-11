using System;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Media.Imaging;
using Avalonia.Threading;
using frontend.Helpers;
using frontend.Models;

namespace frontend.Views
{
    public partial class FormLogin : UserControl
    {
        public event EventHandler? OnLoginSuccess;

        private CancellationTokenSource? _cameraCts;

        public FormLogin()
        {
            InitializeComponent();
        }

        #region Login y Registro

        private async void BtnLogin_Click(object? sender, RoutedEventArgs e)
        {
            string usuario = TxtUser.Text?.Trim() ?? string.Empty;
            string contrasena = TxtPass.Text?.Trim() ?? string.Empty;

            if (string.IsNullOrEmpty(usuario) || string.IsNullOrEmpty(contrasena))
            {
                TxtLoginStatus.Text = "Por favor ingrese usuario y contraseña.";
                return;
            }

            TxtLoginStatus.Foreground = Avalonia.Media.Brushes.Gray;
            TxtLoginStatus.Text = "Iniciando sesión...";
            BtnLogin.IsEnabled = false;

            try
            {
                var (exito, mensaje) = await ApiService.LoginAsync(usuario, contrasena);

                if (exito)
                {
                    TxtLoginStatus.Foreground = Avalonia.Media.Brushes.Green;
                    TxtLoginStatus.Text = mensaje;

                    // Apagar cámara si estaba encendida
                    DetenerCamara();

                    // Disparar evento para navegar a FormCaptura (Ventana 2)
                    OnLoginSuccess?.Invoke(this, EventArgs.Empty);
                }
                else
                {
                    TxtLoginStatus.Foreground = Avalonia.Media.Brushes.Red;
                    TxtLoginStatus.Text = mensaje;
                }
            }
            finally
            {
                BtnLogin.IsEnabled = true;
            }
        }

        private void BtnShowReg_Click(object? sender, RoutedEventArgs e)
        {
            LoginPanel.IsVisible = false;
            RegisterPanel.IsVisible = true;
            TxtRegisterStatus.Text = string.Empty;
        }

        private void BtnBackToLogin_Click(object? sender, RoutedEventArgs e)
        {
            RegisterPanel.IsVisible = false;
            LoginPanel.IsVisible = true;
            TxtLoginStatus.Text = string.Empty;
        }

        private async void BtnSaveRegister_Click(object? sender, RoutedEventArgs e)
        {
            string nombre = RegNombre.Text?.Trim() ?? string.Empty;
            string apPaterno = RegApellidoPaterno.Text?.Trim() ?? string.Empty;
            string apMaterno = RegApellidoMaterno.Text?.Trim() ?? string.Empty;
            string correo = RegCorreo.Text?.Trim() ?? string.Empty;
            string usuario = RegUsuario.Text?.Trim() ?? string.Empty;
            string contrasena = RegPassword.Text?.Trim() ?? string.Empty;

            if (string.IsNullOrEmpty(nombre) || string.IsNullOrEmpty(apPaterno) ||
                string.IsNullOrEmpty(apMaterno) || string.IsNullOrEmpty(correo) ||
                string.IsNullOrEmpty(usuario) || string.IsNullOrEmpty(contrasena))
            {
                TxtRegisterStatus.Foreground = Avalonia.Media.Brushes.Red;
                TxtRegisterStatus.Text = "Todos los campos son obligatorios.";
                return;
            }

            TxtRegisterStatus.Foreground = Avalonia.Media.Brushes.Gray;
            TxtRegisterStatus.Text = "Guardando en base de datos...";

            var dto = new UsuarioRegistroDTO
            {
                Nombre = nombre,
                ApellidoPaterno = apPaterno,
                ApellidoMaterno = apMaterno,
                Correo = correo,
                Usuario = usuario,
                Contrasena = contrasena
            };

            var (exito, mensaje) = await ApiService.RegisterAsync(dto);

            if (exito)
            {
                TxtRegisterStatus.Foreground = Avalonia.Media.Brushes.Green;
                TxtRegisterStatus.Text = "¡Registro exitoso! Volviendo al login...";
                await Task.Delay(1500);

                // Limpiar campos y volver al login
                RegNombre.Text = string.Empty;
                RegApellidoPaterno.Text = string.Empty;
                RegApellidoMaterno.Text = string.Empty;
                RegCorreo.Text = string.Empty;
                RegUsuario.Text = string.Empty;
                RegPassword.Text = string.Empty;

                RegisterPanel.IsVisible = false;
                LoginPanel.IsVisible = true;
                TxtLoginStatus.Foreground = Avalonia.Media.Brushes.Green;
                TxtLoginStatus.Text = "Usuario registrado. Inicie sesión.";
            }
            else
            {
                TxtRegisterStatus.Foreground = Avalonia.Media.Brushes.Red;
                TxtRegisterStatus.Text = mensaje;
            }
        }

        #endregion

        #region Módulo Mask (Cámara PC con Face Mesh en tiempo real)

        private void BtnMaskON_Click(object? sender, RoutedEventArgs e)
        {
            BtnMaskON.IsEnabled = false;
            BtnMaskOFF.IsEnabled = true;

            if (_cameraCts != null) return;

            _cameraCts = new CancellationTokenSource();
            CameraPlaceholder.IsVisible = false;

            _ = Task.Run(() => LeerStreamMallaFacialAsync(_cameraCts.Token));
        }

        private void BtnMaskOFF_Click(object? sender, RoutedEventArgs e)
        {
            DetenerCamara();
        }

        private void DetenerCamara()
        {
            try
            {
                _cameraCts?.Cancel();
                _cameraCts?.Dispose();
                _cameraCts = null;
            }
            catch { }

            BtnMaskON.IsEnabled = true;
            BtnMaskOFF.IsEnabled = false;
            CameraStreamImage.Source = null;
            CameraPlaceholder.IsVisible = true;
        }

        private async Task LeerStreamMallaFacialAsync(CancellationToken token)
        {
            try
            {
                using var stream = await ApiService.GetVideoMaskAsync(token);
                var buffer = new byte[16384];
                var memoryStream = new MemoryStream();

                while (!token.IsCancellationRequested)
                {
                    int bytesRead = await stream.ReadAsync(buffer, 0, buffer.Length, token);
                    if (bytesRead == 0) break;

                    memoryStream.Write(buffer, 0, bytesRead);
                    byte[] data = memoryStream.ToArray();

                    var frames = ExtraerFramesJpeg(data);

                    if (frames.Count > 0)
                    {
                        byte[] ultimoFrame = frames[^1];

                        await Dispatcher.UIThread.InvokeAsync(() =>
                        {
                            try
                            {
                                using var frameMs = new MemoryStream(ultimoFrame);
                                CameraStreamImage.Source = new Bitmap(frameMs);
                            }
                            catch { }
                        });

                        memoryStream.SetLength(0);
                    }
                }
            }
            catch (OperationCanceledException)
            {
                // Cancelación esperada al presionar OFF
            }
            catch (Exception)
            {
                await Dispatcher.UIThread.InvokeAsync(() =>
                {
                    CameraPlaceholder.IsVisible = true;
                    BtnMaskON.IsEnabled = true;
                    BtnMaskOFF.IsEnabled = false;
                });
            }
        }

        private List<byte[]> ExtraerFramesJpeg(byte[] data)
        {
            var frames = new List<byte[]>();
            int inicio = -1;

            for (int i = 0; i < data.Length - 1; i++)
            {
                // Marcador SOI JPEG (0xFF, 0xD8)
                if (data[i] == 0xFF && data[i + 1] == 0xD8)
                {
                    inicio = i;
                }
                // Marcador EOI JPEG (0xFF, 0xD9)
                else if (data[i] == 0xFF && data[i + 1] == 0xD9 && inicio != -1)
                {
                    int fin = i + 2;
                    int length = fin - inicio;
                    byte[] frame = new byte[length];
                    Array.Copy(data, inicio, frame, 0, length);
                    frames.Add(frame);
                    inicio = -1;
                }
            }

            return frames;
        }

        #endregion
    }
}

