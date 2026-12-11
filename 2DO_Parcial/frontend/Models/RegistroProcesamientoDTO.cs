using System;
using System.Text.Json.Serialization;

namespace frontend.Models
{
    public class RegistroProcesamientoDTO
    {
        [JsonPropertyName("id_registro")]
        public int IdRegistro { get; set; }

        public string CodigoRegistro => $"R{IdRegistro}";

        [JsonPropertyName("id_usuario")]
        public int IdUsuario { get; set; }

        [JsonPropertyName("filtro")]
        public string Filtro { get; set; } = string.Empty;

        [JsonPropertyName("kernel_size")]
        public string KernelSize { get; set; } = "1x1";

        [JsonPropertyName("umbral")]
        public int Umbral { get; set; } = 128;

        [JsonPropertyName("iter_erode")]
        public int IterErode { get; set; } = 0;

        [JsonPropertyName("iter_dilate")]
        public int IterDilate { get; set; } = 0;

        [JsonPropertyName("algoritmo")]
        public string Algoritmo { get; set; } = string.Empty;

        [JsonPropertyName("contenido_resultado")]
        public string ContenidoResultado { get; set; } = string.Empty;

        [JsonPropertyName("fecha_procesamiento")]
        public string FechaProcesamiento { get; set; } = string.Empty;

        public string DetalleResumen => $"{Filtro} ({KernelSize}) | {Algoritmo}";
    }

    public class RespuestaConsultaRegistrosDTO
    {
        [JsonPropertyName("estatus")]
        public string Estatus { get; set; } = string.Empty;

        [JsonPropertyName("registros")]
        public System.Collections.Generic.List<RegistroProcesamientoDTO> Registros { get; set; } = new();
    }
}

