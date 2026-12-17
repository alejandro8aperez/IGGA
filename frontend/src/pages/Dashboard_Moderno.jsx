import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { API } from '../config/api';
import { useAuth } from '../context/AuthContext';
import axiosInstance from '../config/axiosConfig';
import {
    LayoutDashboard, Target, DollarSign, Activity, Users, AlertCircle,
    RotateCcw, FileText, HeartHandshake
} from 'lucide-react';

export default function Dashboard() {
    useAuth();
    const navigate = useNavigate();
    const [data, setData] = useState({
        resumen: { total_clientes: 0, total_cotizaciones: 0, ventas_totales: 0, compras_totales: 0, balance: 0 },
        movimientos: [],
        rrhh: { total_empleados: 0, total_proyectos: 0 },
    });
    const [loading, setLoading] = useState(true);
    const [calculatingKPIs, setCalculatingKPIs] = useState(false);
    const [error, setError] = useState(null);
    const [timeRange, setTimeRange] = useState('mes');

    useEffect(() => {
        fetchDashboardData();
    }, []);

    const fetchDashboardData = async () => {
        try {
            setLoading(true);
            setError(null);
            // ✅ CORREGIDO: Usar API.DASHBOARD.STATS en lugar de API.BASE + '/dashboard/stats/'
            const response = await axiosInstance.get(API.DASHBOARD.STATS);
            const stats = response.data;
            setData({
                resumen:     stats.resumen     || {},
                movimientos: stats.movimientos || [],
                rrhh:        stats.rrhh        || {},
            });
        } catch (err) {
            console.error('Error fetching dashboard data:', err);
            setError('Error al cargar datos del dashboard. Verifica la conexión con el servidor.');
        } finally {
            setLoading(false);
        }
    };

    const calcularKPIs = async () => {
        setCalculatingKPIs(true);
        try {
            await axiosInstance.post(API.KPIS.CALCULAR);
            await fetchDashboardData();
        } catch (err) {
            console.error('Error calculating KPIs:', err);
        } finally {
            setCalculatingKPIs(false);
        }
    };

    if (loading) {
        return (
            <div style={{ 
                display: 'flex', 
                justifyContent: 'center', 
                alignItems: 'center', 
                height: '50vh',
                background: 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)',
                borderRadius: '16px'
            }}>
                <div style={{ textAlign: 'center' }}>
                    <div style={{ 
                        width: '50px', 
                        height: '50px', 
                        border: '4px solid rgba(102, 126, 234, 0.2)', 
                        borderTop: '4px solid #667eea', 
                        borderRadius: '50%',
                        animation: 'spin 1s linear infinite',
                        margin: '0 auto 1rem'
                    }}></div>
                    <div style={{ color: '#667eea', fontWeight: '600', fontSize: '1.1rem' }}>
                        Cargando dashboard...
                    </div>
                </div>
                <style>{`@keyframes spin{from{transform:rotate(0)}to{transform:rotate(360deg)}}`}</style>
            </div>
        );
    }

    if (error) {
        return (
            <div style={{ 
                display: 'flex', 
                justifyContent: 'center', 
                alignItems: 'center', 
                height: '50vh',
                background: '#f8fafc'
            }}>
                <div style={{
                    background: '#fee2e2',
                    border: '1px solid #ef4444',
                    borderRadius: '12px',
                    padding: '2rem',
                    textAlign: 'center',
                    maxWidth: '500px'
                }}>
                    <AlertCircle size={48} style={{ color: '#dc2626', marginBottom: '1rem' }} />
                    <h3 style={{ color: '#dc2626', margin: '0 0 0.5rem 0' }}>
                        Error en Dashboard
                    </h3>
                    <p style={{ color: '#991b1b', margin: 0 }}>
                        {error}
                    </p>
                    <button 
                        onClick={() => setError(null)}
                        style={{
                            background: '#ef4444',
                            color: 'white',
                            border: 'none',
                            padding: '0.75rem 1.5rem',
                            borderRadius: '8px',
                            fontSize: '1rem',
                            fontWeight: '600',
                            cursor: 'pointer',
                            marginTop: '1rem'
                        }}
                    >
                        Reintentar
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div style={{ 
            background: '#f8fafc',
            minHeight: '100vh',
            padding: '1rem'
        }}>
            {/* Header */}
            <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between', 
                alignItems: 'center', 
                marginBottom: '2rem' 
            }}>
                <div>
                    <h2 style={{ 
                        fontSize: '1.8rem', 
                        fontWeight: '700', 
                        color: '#1a202c',
                        margin: '0 0 0.5rem 0',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.75rem'
                    }}>
                        <LayoutDashboard size={32} style={{ color: '#667eea' }} />
                        Dashboard Principal
                    </h2>
                    <p style={{ color: '#718096', margin: 0, fontSize: '1rem' }}>
                        Vista general del negocio
                    </p>
                </div>
                <div style={{ display: 'flex', gap: '1rem' }}>
                    <select
                        value={timeRange}
                        onChange={(e) => setTimeRange(e.target.value)}
                        style={{
                            padding: '0.75rem 1rem',
                            border: '1px solid #e2e8f0',
                            borderRadius: '12px',
                            fontSize: '1rem',
                            outline: 'none',
                            background: 'white',
                            cursor: 'pointer'
                        }}
                    >
                        <option value="hoy">Hoy</option>
                        <option value="semana">Esta Semana</option>
                        <option value="mes">Este Mes</option>
                        <option value="año">Este Año</option>
                    </select>
                    <button
                        onClick={calcularKPIs}
                        disabled={calculatingKPIs}
                        style={{
                            background: calculatingKPIs 
                                ? '#9ca3af' 
                                : 'linear-gradient(135deg, #48bb78 0%, #38a169 100%)',
                            color: 'white',
                            border: 'none',
                            padding: '0.75rem 1.5rem',
                            borderRadius: '12px',
                            fontSize: '1rem',
                            fontWeight: '600',
                            cursor: calculatingKPIs ? 'not-allowed' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.5rem',
                            boxShadow: calculatingKPIs 
                                ? 'none' 
                                : '0 4px 15px rgba(72, 187, 120, 0.3)',
                            transition: 'all 0.2s'
                        }}
                        onMouseOver={(e) => {
                            if (!calculatingKPIs) {
                                e.target.style.transform = 'translateY(-2px)';
                                e.target.style.boxShadow = '0 8px 25px rgba(72, 187, 120, 0.4)';
                            }
                        }}
                        onMouseOut={(e) => {
                            if (!calculatingKPIs) {
                                e.target.style.transform = 'translateY(0)';
                                e.target.style.boxShadow = '0 4px 15px rgba(72, 187, 120, 0.3)';
                            }
                        }}
                    >
                        <RotateCcw size={20} />
                        {calculatingKPIs ? 'Calculando...' : 'Actualizar KPIs'}
                    </button>
                </div>
            </div>

            {/* Error Display */}
            {error && (
                <div style={{ 
                    background: '#fed7d7',
                    border: '1px solid #feb2b2',
                    borderRadius: '12px',
                    padding: '1rem',
                    marginBottom: '2rem',
                    color: '#c53030',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '1rem'
                }}>
                    <AlertCircle size={20} />
                    <div style={{ flex: 1 }}>
                        <strong>Error:</strong> {error}
                    </div>
                    <button 
                        onClick={() => setError(null)}
                        style={{
                            background: '#e53e3e',
                            color: 'white',
                            border: 'none',
                            padding: '0.5rem 1rem',
                            borderRadius: '6px',
                            cursor: 'pointer'
                        }}
                    >
                        Cerrar
                    </button>
                </div>
            )}

            {/* Stats Grid */}
            <div style={{ 
                display: 'grid', 
                gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', 
                gap: '1.5rem', 
                marginBottom: '2rem' 
            }}>
                <div style={{
                    background: 'white',
                    borderRadius: '16px',
                    padding: '1.5rem',
                    boxShadow: '0 4px 20px rgba(0,0,0,0.08)',
                    border: '1px solid #e2e8f0'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
                        <div style={{
                            width: '50px',
                            height: '50px',
                            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                            borderRadius: '12px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: 'white'
                        }}>
                            <Users size={24} />
                        </div>
                        <div>
                            <h3 style={{ 
                                fontSize: '1.1rem', 
                                fontWeight: '600', 
                                color: '#2d3748',
                                margin: '0 0 0.25rem 0'
                            }}>
                                Clientes
                            </h3>
                            <p style={{ color: '#718096', margin: 0, fontSize: '0.875rem' }}>
                                Total registrados
                            </p>
                        </div>
                    </div>
                    <p style={{ fontSize: '2rem', fontWeight: '700', color: '#667eea', margin: '0' }}>
                        {data.resumen?.total_clientes ?? 0}
                    </p>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.5rem' }}>
                        <Users size={14} style={{ color: '#667eea' }} />
                        <span style={{ color: '#718096', fontSize: '0.875rem' }}>
                            {data.resumen?.total_cotizaciones ?? 0} cotizaciones
                        </span>
                    </div>
                </div>

                <div style={{
                    background: 'white',
                    borderRadius: '16px',
                    padding: '1.5rem',
                    boxShadow: '0 4px 20px rgba(0,0,0,0.08)',
                    border: '1px solid #e2e8f0'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
                        <div style={{
                            width: '50px',
                            height: '50px',
                            background: 'linear-gradient(135deg, #38b2ac 0%, #319795 100%)',
                            borderRadius: '12px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: 'white'
                        }}>
                            <Activity size={24} />
                        </div>
                        <div>
                            <h3 style={{ 
                                fontSize: '1.1rem', 
                                fontWeight: '600', 
                                color: '#2d3748',
                                margin: '0 0 0.25rem 0'
                            }}>
                                Transacciones
                            </h3>
                            <p style={{ color: '#718096', margin: 0, fontSize: '0.875rem' }}>
                                Del período
                            </p>
                        </div>
                    </div>
                    <p style={{ fontSize: '2rem', fontWeight: '700', color: '#38b2ac', margin: '0' }}>
                        ${(data.resumen?.ventas_totales || 0).toLocaleString('es-CO', { maximumFractionDigits: 0 })}
                    </p>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.5rem' }}>
                        <DollarSign size={14} style={{ color: '#38b2ac' }} />
                        <span style={{ color: '#718096', fontSize: '0.875rem' }}>
                            Compras: ${(data.resumen?.compras_totales || 0).toLocaleString('es-CO', { maximumFractionDigits: 0 })}
                        </span>
                    </div>
                </div>
            </div>

            {/* Bottom Grid */}
            <div style={{ 
                display: 'grid', 
                gridTemplateColumns: '1fr 1fr', 
                gap: '1.5rem' 
            }}>
                {/* Top Products */}
                <div style={{
                    background: 'white',
                    borderRadius: '16px',
                    padding: '1.5rem',
                    boxShadow: '0 4px 20px rgba(0,0,0,0.08)',
                    border: '1px solid #e2e8f0'
                }}>
                    <h3 style={{ 
                        fontSize: '1.2rem', 
                        fontWeight: '600', 
                        color: '#2d3748',
                        marginBottom: '1.5rem',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}>
                        <Activity size={20} style={{ color: '#667eea' }} />
                        Movimientos Recientes
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                        {(data.movimientos || []).map((mov, index) => (
                            <div key={index} style={{
                                display: 'flex',
                                justifyContent: 'space-between',
                                alignItems: 'center',
                                padding: '1rem',
                                background: '#f8fafc',
                                borderRadius: '8px',
                                border: '1px solid #e2e8f0'
                            }}>
                                <div>
                                    <h4 style={{ 
                                        fontSize: '0.9rem', 
                                        fontWeight: '600', 
                                        color: '#2d3748',
                                        margin: '0 0 0.25rem 0'
                                    }}>
                                        {mov.producto}
                                    </h4>
                                    <p style={{ color: '#718096', margin: 0, fontSize: '0.8rem' }}>
                                        {mov.tipo}
                                    </p>
                                </div>
                                <div style={{ textAlign: 'right' }}>
                                    <p style={{ 
                                        fontSize: '1rem', 
                                        fontWeight: '700', 
                                        color: mov.tipo.includes('Entrada') ? '#10b981' : '#ef4444',
                                        margin: 0
                                    }}>
                                        {mov.tipo.includes('Entrada') ? '+' : '-'}{mov.cantidad}
                                    </p>
                                    <span style={{ fontSize: '0.7rem', color: '#a0aec0' }}>
                                        {new Date(mov.fecha).toLocaleDateString()}
                                    </span>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Quick Actions */}
                <div style={{
                    background: 'white',
                    borderRadius: '16px',
                    padding: '1.5rem',
                    boxShadow: '0 4px 20px rgba(0,0,0,0.08)',
                    border: '1px solid #e2e8f0'
                }}>
                    <h3 style={{ 
                        fontSize: '1.2rem', 
                        fontWeight: '600', 
                        color: '#2d3748',
                        marginBottom: '1.5rem',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}>
                        <Target size={20} style={{ color: '#667eea' }} />
                        Acciones Rápidas
                    </h3>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.85rem' }}>
                        {[
                            { label: 'CRM', path: '/crm', Icon: Users, bg: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', shadow: 'rgba(102, 126, 234, 0.3)' },
                            { label: 'INFORME DIARIO', path: '/informe-diario-proy', Icon: FileText, bg: 'linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)', shadow: 'rgba(99, 102, 241, 0.35)' },
                            { label: 'INFORME SEMANAL', path: '/informe-semanal', Icon: FileText, bg: 'linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%)', shadow: 'rgba(14, 165, 233, 0.35)' },
                            { label: 'INFORME MENSUAL', path: '/informe-mensual', Icon: FileText, bg: 'linear-gradient(135deg, #8b5cf6 0%, #6d28d9 100%)', shadow: 'rgba(139, 92, 246, 0.35)' },
                            { label: 'RECURSOS HUMANOS', path: '/rrhh', Icon: HeartHandshake, bg: 'linear-gradient(135deg, #f43f5e 0%, #be123c 100%)', shadow: 'rgba(244, 63, 94, 0.35)' },
                        ].map(({ label, path, Icon, bg, shadow }) => (
                            <button
                                key={path}
                                onClick={() => navigate(path)}
                                style={{
                                    background: bg,
                                    color: 'white',
                                    border: 'none',
                                    padding: '1rem 0.5rem',
                                    borderRadius: '12px',
                                    fontSize: '0.85rem',
                                    fontWeight: '600',
                                    cursor: 'pointer',
                                    display: 'flex',
                                    flexDirection: 'column',
                                    alignItems: 'center',
                                    gap: '0.5rem',
                                    boxShadow: `0 4px 15px ${shadow}`,
                                    transition: 'all 0.2s'
                                }}
                                onMouseOver={(e) => { e.currentTarget.style.transform = 'translateY(-2px)'; e.currentTarget.style.boxShadow = `0 8px 25px ${shadow}`; }}
                                onMouseOut={(e) => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.boxShadow = `0 4px 15px ${shadow}`; }}
                            >
                                <Icon size={22} />
                                {label}
                            </button>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
}
