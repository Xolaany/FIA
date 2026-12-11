using System;
using System.IO;
using System.Threading.Tasks;
using System.Collections.Generic;
using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Media.Imaging;
using frontend.Helpers;
using frontend.Models;

namespace frontend.Views
{
    public partial class FormConsulta : UserControl
    {
        private readonly string? _returnImagePath;
        private readonly int _returnIdImagen;

        public FormConsulta()
        {
            InitializeComponent();
            CargarRegistrosAsync();
        }

        public FormConsulta(string returnImagePath, int returnIdImagen = 0) : this()
        {
            _returnImagePath = returnImagePath;
            _returnIdImagen = returnIdImagen;
        }

        private async void CargarRegistrosAsync()
        {
            TxtStatus.Text = "Estado: Consultando registros en PostgreSQL...";
            PlaceholderDetalle.IsVisible = true;
            ImgProcesadaGuardada.Source = null;

            int? idUsuario = UserSession.IdUsuario > 0 ? UserSession.IdUsuario : null;
            var registros = await ApiService.ConsultarRegistrosAsync(idUsuario);

            ListRegistros.ItemsSource = registros;

            if (registros.Count > 0)
            {
                TxtSinRegistros.IsVisible = false;
                TxtStatus.Text = $"Estado: {registros.Count} registros cargados desde SQL";
                ListRegistros.SelectedIndex = 0; // Seleccionar el primero por defecto
            }
            else
            {
                TxtSinRegistros.IsVisible = true;
                TxtStatus.Text = "Estado: No hay registros guardados en la base de datos";
            }
        }

        private async void ListRegistros_SelectionChanged(object? sender, SelectionChangedEventArgs e)
        {
            if (ListRegistros.SelectedItem is RegistroProcesamientoDTO reg)
            {
                TxtTituloRegistro.Text = $"Registro {reg.CodigoRegistro} (Img Process)";
                TxtInfoFiltro.Text = $"Filtro: {reg.Filtro} ({reg.KernelSize}) | Algoritmo: {reg.Algoritmo}";
                TxtContenidoResultado.Text = reg.ContenidoResultado;

                TxtStatus.Text = $"Estado: Descargando imagen procesada de {reg.CodigoRegistro}...";

                byte[]? imgBytes = await ApiService.ObtenerImagenRegistroAsync(reg.IdRegistro);
                if (imgBytes != null && imgBytes.Length > 0)
                {
                    using var ms = new MemoryStream(imgBytes);
                    ImgProcesadaGuardada.Source = new Bitmap(ms);
                    PlaceholderDetalle.IsVisible = false;
                    TxtStatus.Text = $"Estado: {reg.CodigoRegistro} desplegado correctamente";
                }
                else
                {
                    PlaceholderDetalle.IsVisible = true;
                    TxtStatus.Text = $"Estado: No se pudo obtener la imagen binaria de {reg.CodigoRegistro}";
                }
            }
        }

        private void BtnRefrescar_Click(object? sender, RoutedEventArgs e)
        {
            CargarRegistrosAsync();
        }

        private void BtnVolver_Click(object? sender, RoutedEventArgs e)
        {
            if (!string.IsNullOrEmpty(_returnImagePath) && File.Exists(_returnImagePath))
            {
                MainWindow.Instance?.NavigateTo(new FormProcesamiento(_returnImagePath, _returnIdImagen));
            }
            else
            {
                MainWindow.Instance?.NavigateTo(new FormCaptura());
            }
        }
    }
}

