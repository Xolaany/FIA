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

namespace frontend.Views
{
    public partial class FormCaptura : UserControl
    {
        private CancellationTokenSource? _cts;
        private string? _selectedFilePath;
        private byte[]? _currentLiveBytes;
        private int _idImagenCapturada = 0;
        private bool _isFrozen = false;

        public FormCaptura()
        {
            InitializeComponent();
        }

        #region Encendido / Apagado / Reanudación de Cámara

        private void BtnON_Click(object? sender, RoutedEventArgs e)
        {
            IniciarCamara();
        }

        private void IniciarCamara()
        {
            _isFrozen = false;
            BtnON.IsEnabled = false;
            BtnOFF.IsEnabled = true;
            BtnReanudarCamara.IsVisible = false;
            BtnTomarFoto.Content = "Tomar Foto";

            TxtViewTitle.Text = "CAM Celular (En Vivo)";
            TxtModeBadge.Text = "[ Modo: Transmisión ]";
            TxtModeBadge.Foreground = Avalonia.Media.Brushes.DodgerBlue;

            if (_cts != null) return;

            _cts = new CancellationTokenSource();
            PlaceholderDisplay.IsVisible = false;
            TxtStatus.Text = "Estado: Conectando a transmisión...";

            _ = Task.Run(() => ReadVideoStreamAsync(_cts.Token));
        }

        private void BtnOFF_Click(object? sender, RoutedEventArgs e)
        {
            DetenerCamara();
        }

        private void DetenerCamara()
        {
            if (_cts != null)
            {
                _cts.Cancel();
                _cts.Dispose();
                _cts = null;
            }

            _isFrozen = false;
            BtnON.IsEnabled = true;
            BtnOFF.IsEnabled = false;
            BtnReanudarCamara.IsVisible = false;
            BtnTomarFoto.Content = "Tomar Foto";

            MainDisplayImage.Source = null;
            _currentLiveBytes = null;
            PlaceholderDisplay.IsVisible = true;
            TxtPlaceholderMain.Text = "[ CÁMARA APAGADA ]";
            TxtPlaceholderSub.Text = "Presione ON para iniciar vista previa";
            TxtViewTitle.Text = "CAM Celular";
            TxtModeBadge.Text = "[ Apagada ]";
            TxtModeBadge.Foreground = Avalonia.Media.Brushes.Gray;
            TxtStatus.Text = "Estado: Cámara Apagada";
        }

        private void BtnReanudarCamara_Click(object? sender, RoutedEventArgs e)
        {
            IniciarCamara();
        }

        private async Task ReadVideoStreamAsync(CancellationToken token)
        {
            try
            {
                using var stream = await ApiService.GetVideo(token);
                var buffer = new byte[8192];
                var rawData = new List<byte>();

                int bytesRead;

                while (!token.IsCancellationRequested && (bytesRead = await stream.ReadAsync(buffer, 0, buffer.Length, token)) > 0)
                {
                    if (_isFrozen) continue;

                    for (int i = 0; i < bytesRead; i++)
                    {
                        rawData.Add(buffer[i]);
                    }

                    byte[] data = rawData.ToArray();

                    int start = FindJpegHeader(data, 0);
                    int end = FindJpegFooter(data, start);

                    if (start != -1 && end != -1 && end > start)
                    {
                        int length = (end + 2) - start;
                        byte[] frameBytes = new byte[length];
                        Array.Copy(data, start, frameBytes, 0, length);

                        rawData.RemoveRange(0, end + 2);

                        try
                        {
                            _currentLiveBytes = frameBytes;
                            using var frameStream = new MemoryStream(frameBytes);
                            var bitmap = new Bitmap(frameStream);

                            await Dispatcher.UIThread.InvokeAsync(() =>
                            {
                                if (!_isFrozen)
                                {
                                    MainDisplayImage.Source = bitmap;
                                    TxtStatus.Text = "Estado: Transmitiendo en Vivo";
                                }
                            });
                        }
                        catch { }
                    }
                }
            }
            catch (OperationCanceledException) { }
            catch (Exception)
            {
                await Dispatcher.UIThread.InvokeAsync(() =>
                {
                    if (!_isFrozen)
                    {
                        PlaceholderDisplay.IsVisible = true;
                        BtnON.IsEnabled = true;
                        BtnOFF.IsEnabled = false;
                        TxtStatus.Text = "Estado: Error en la transmisión";
                    }
                });
            }
        }

        private int FindJpegHeader(byte[] data, int startIndex)
        {
            for (int i = startIndex; i < data.Length - 1; i++)
            {
                if (data[i] == 0xFF && data[i + 1] == 0xD8) return i;
            }
            return -1;
        }

        private int FindJpegFooter(byte[] data, int startIndex)
        {
            if (startIndex == -1) return -1;
            for (int i = startIndex; i < data.Length - 1; i++)
            {
                if (data[i] == 0xFF && data[i + 1] == 0xD9) return i;
            }
            return -1;
        }

        #endregion

        #region Tomar Foto y Preprocesamiento

        private async void BtnTomarFoto_Click(object? sender, RoutedEventArgs e)
        {
            if (_isFrozen)
            {
                IniciarCamara();
                TxtStatus.Text = "Estado: Cámara reanudada. Encuadre y vuelva a presionar 'Tomar Foto'.";
                return;
            }

            if (_currentLiveBytes != null && _currentLiveBytes.Length > 0)
            {
                _isFrozen = true;

                DirectoryInfo? currentDir = new DirectoryInfo(AppDomain.CurrentDomain.BaseDirectory);
                while (currentDir != null && (currentDir.Name == "bin" || currentDir.Name == "Debug" || currentDir.Name == "Release" || currentDir.Name.StartsWith("net") || currentDir.Name == "frontend"))
                {
                    currentDir = currentDir.Parent;
                }

                string rootPath = currentDir?.FullName ?? AppDomain.CurrentDomain.BaseDirectory;
                string directory = Path.Combine(rootPath, "captures");
                Directory.CreateDirectory(directory);

                string filename = $"capture_{DateTime.Now:yyyyMMdd_HHmmss}.png";
                _selectedFilePath = Path.Combine(directory, filename);
                byte[] capturedSnapshot = (byte[])_currentLiveBytes.Clone();

                // Guardar directamente los bytes del fotograma capturado en disco
                File.WriteAllBytes(_selectedFilePath, capturedSnapshot);

                // Desplegar la foto congelada en la vista única
                using var stream = File.OpenRead(_selectedFilePath);
                MainDisplayImage.Source = new Bitmap(stream);
                PlaceholderDisplay.IsVisible = false;

                TxtViewTitle.Text = "Foto Tomada (Congelada)";
                TxtModeBadge.Text = "[ Modo: Captura Fija ]";
                TxtModeBadge.Foreground = Avalonia.Media.Brushes.LightGreen;
                BtnTomarFoto.Content = "Tomar Otra Foto";
                BtnReanudarCamara.IsVisible = true;
                BtnPreprocesamiento.IsEnabled = true;

                TxtStatus.Text = $"Estado: Guardando foto original ({filename}) en PostgreSQL...";

                int idUsuario = UserSession.IdUsuario > 0 ? UserSession.IdUsuario : 1;
                _idImagenCapturada = await ApiService.GuardarImagenOriginalAsync(idUsuario, filename, capturedSnapshot);

                if (_idImagenCapturada > 0)
                {
                    TxtStatus.Text = $"Estado: Captura lista y guardada en BD (ID: {_idImagenCapturada})";
                }
                else
                {
                    TxtStatus.Text = $"Estado: Captura lista ({filename})";
                }
            }
            else
            {
                TxtStatus.Text = "Estado: Encienda la cámara para capturar foto.";
            }
        }

        private void BtnPreprocesamiento_Click(object? sender, RoutedEventArgs e)
        {
            if (string.IsNullOrEmpty(_selectedFilePath) || !File.Exists(_selectedFilePath))
            {
                TxtStatus.Text = "Estado: Primero toma una foto antes de continuar.";
                return;
            }

            DetenerCamara();
            
            // Navegar directamente a la Ventana 3 enviando la ruta de la foto congelada y su id_imagen en BD
            MainWindow.Instance?.NavigateTo(new FormProcesamiento(_selectedFilePath, _idImagenCapturada));
        }

        #endregion
    }
}
